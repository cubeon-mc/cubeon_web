use std::{
    collections::{HashMap, HashSet},
    fs,
    io::Write,
    path::{Path, PathBuf},
    sync::{Arc, Mutex},
};

use serde_json::Value;
use tauri::{ipc::Response, path::BaseDirectory, AppHandle, Manager, State};
use tauri_plugin_dialog::DialogExt;
use tempfile::NamedTempFile;

const DATA_DIRECTORY: &str = ".cubeon-bench";

#[derive(Clone)]
struct ProjectStore {
    selected_directory: Arc<Mutex<Option<PathBuf>>>,
    pending_directory: Arc<Mutex<Option<PathBuf>>>,
    settings_file: Arc<PathBuf>,
    active_asset_writes: Arc<Mutex<HashMap<String, NamedTempFile>>>,
}

impl ProjectStore {
    fn new(settings_file: PathBuf) -> Self {
        let selected = fs::read_to_string(&settings_file)
            .ok()
            .and_then(|value| serde_json::from_str::<String>(&value).ok())
            .map(PathBuf::from)
            .filter(|path| path.is_dir())
            .and_then(|path| fs::canonicalize(path).ok());
        Self {
            selected_directory: Arc::new(Mutex::new(selected)),
            pending_directory: Arc::new(Mutex::new(None)),
            settings_file: Arc::new(settings_file),
            active_asset_writes: Arc::new(Mutex::new(HashMap::new())),
        }
    }

    fn directory(&self) -> Result<Option<PathBuf>, String> {
        self.selected_directory
            .lock()
            .map(|directory| directory.clone())
            .map_err(|_| "The project folder setting is unavailable.".to_owned())
    }

    fn data_directory(root: &Path) -> PathBuf {
        root.join(DATA_DIRECTORY)
    }

    fn stage_directory(&self, selected: PathBuf) -> Result<PathBuf, String> {
        if !selected.is_dir() {
            return Err("Choose an existing folder for Cubeon Bench projects.".to_owned());
        }
        let selected = fs::canonicalize(selected).map_err(|error| error.to_string())?;
        *self
            .pending_directory
            .lock()
            .map_err(|_| "The project folder selection is unavailable.".to_owned())? =
            Some(selected.clone());
        Ok(selected)
    }

    fn is_staged_directory(&self, selected: &Path) -> Result<bool, String> {
        let selected = fs::canonicalize(selected).map_err(|error| error.to_string())?;
        self.pending_directory
            .lock()
            .map(|pending| pending.as_deref() == Some(selected.as_path()))
            .map_err(|_| "The project folder selection is unavailable.".to_owned())
    }

    fn take_staged_directory(&self, selected: &Path) -> Result<PathBuf, String> {
        let selected = fs::canonicalize(selected).map_err(|error| error.to_string())?;
        let mut pending = self
            .pending_directory
            .lock()
            .map_err(|_| "The project folder selection is unavailable.".to_owned())?;
        if pending.as_deref() != Some(selected.as_path()) {
            return Err("Choose the project folder using Cubeon Bench's folder picker.".to_owned());
        }
        pending.take();
        Ok(selected)
    }

    fn set_directory(&self, selected: PathBuf) -> Result<String, String> {
        if !self
            .active_asset_writes
            .lock()
            .map_err(|_| "Project files are being saved.".to_owned())?
            .is_empty()
        {
            return Err(
                "Wait for imported project files to finish saving before changing folders."
                    .to_owned(),
            );
        }
        if !selected.is_dir() {
            return Err("Choose an existing folder for Cubeon Bench projects.".to_owned());
        }
        let selected = fs::canonicalize(selected).map_err(|error| error.to_string())?;
        let current = self.directory()?;
        if current.as_deref() == Some(selected.as_path()) {
            return Ok(display_path(&selected));
        }

        let destination_data = Self::data_directory(&selected);
        let destination_workspace = destination_data.join("workspace.json");
        if !destination_workspace.is_file() {
            if let Some(current) = current {
                let source_data = Self::data_directory(&current);
                if source_data.join("workspace.json").is_file() {
                    if destination_data.starts_with(&source_data) {
                        return Err(
                            "Choose a folder outside Cubeon Bench's current project data folder."
                                .to_owned(),
                        );
                    }
                    copy_directory(&source_data, &destination_data)?;
                }
            }
        }
        fs::create_dir_all(&destination_data).map_err(|error| error.to_string())?;
        self.persist_directory(&selected)?;
        *self
            .selected_directory
            .lock()
            .map_err(|_| "The project folder setting is unavailable.".to_owned())? =
            Some(selected.clone());
        Ok(display_path(&selected))
    }

    fn persist_directory(&self, directory: &Path) -> Result<(), String> {
        let value = serde_json::to_vec(&directory.to_string_lossy().into_owned())
            .map_err(|error| error.to_string())?;
        atomic_write(&self.settings_file, &value)
    }

    fn begin_asset_write(&self, id: &str) -> Result<(), String> {
        let path = asset_path(&self.data_directory_for_current()?, id)?;
        let parent = path
            .parent()
            .ok_or_else(|| "The imported project folder is unavailable.".to_owned())?;
        fs::create_dir_all(parent).map_err(|error| error.to_string())?;
        let temporary = NamedTempFile::new_in(parent).map_err(|error| error.to_string())?;
        let mut writes = self
            .active_asset_writes
            .lock()
            .map_err(|_| "The imported project file store is unavailable.".to_owned())?;
        if writes.contains_key(id) {
            return Err("This imported project is already being saved.".to_owned());
        }
        writes.insert(id.to_owned(), temporary);
        Ok(())
    }

    fn append_asset_write(&self, id: &str, bytes: &[u8]) -> Result<(), String> {
        validate_asset_id(id)?;
        let mut writes = self
            .active_asset_writes
            .lock()
            .map_err(|_| "The imported project file store is unavailable.".to_owned())?;
        let temporary = writes
            .get_mut(id)
            .ok_or_else(|| "The imported project save has expired.".to_owned())?;
        temporary
            .write_all(bytes)
            .map_err(|error| error.to_string())
    }

    fn finish_asset_write(&self, id: &str) -> Result<(), String> {
        let temporary = self
            .active_asset_writes
            .lock()
            .map_err(|_| "The imported project file store is unavailable.".to_owned())?
            .remove(id)
            .ok_or_else(|| "The imported project save has expired.".to_owned())?;
        let path = asset_path(&self.data_directory_for_current()?, id)?;
        temporary
            .persist(path)
            .map_err(|error| error.error.to_string())?;
        Ok(())
    }

    fn cancel_asset_write(&self, id: &str) -> Result<(), String> {
        validate_asset_id(id)?;
        self.active_asset_writes
            .lock()
            .map_err(|_| "The imported project file store is unavailable.".to_owned())?
            .remove(id);
        Ok(())
    }

    fn data_directory_for_current(&self) -> Result<PathBuf, String> {
        self.directory()?
            .map(|root| Self::data_directory(&root))
            .ok_or_else(|| "Choose a project folder before saving Cubeon Bench projects.".to_owned())
    }
}

fn display_path(path: &Path) -> String {
    let text = path.to_string_lossy();
    if let Some(rest) = text.strip_prefix("\\\\?\\UNC\\") {
        return format!("\\\\{rest}");
    }
    if let Some(rest) = text.strip_prefix("\\\\?\\") {
        return rest.to_owned();
    }
    text.into_owned()
}

fn atomic_write(path: &Path, bytes: &[u8]) -> Result<(), String> {
    let parent = path
        .parent()
        .ok_or_else(|| "The project file has no parent folder.".to_owned())?;
    fs::create_dir_all(parent).map_err(|error| error.to_string())?;
    let mut temporary = NamedTempFile::new_in(parent).map_err(|error| error.to_string())?;
    temporary
        .write_all(bytes)
        .map_err(|error| error.to_string())?;
    temporary
        .persist(path)
        .map_err(|error| error.error.to_string())?;
    Ok(())
}

fn copy_directory(source: &Path, destination: &Path) -> Result<(), String> {
    fs::create_dir_all(destination).map_err(|error| error.to_string())?;
    for entry in fs::read_dir(source).map_err(|error| error.to_string())? {
        let entry = entry.map_err(|error| error.to_string())?;
        let kind = entry.file_type().map_err(|error| error.to_string())?;
        let target = destination.join(entry.file_name());
        if kind.is_symlink() {
            return Err("The existing project folder contains a symbolic link.".to_owned());
        }
        if kind.is_dir() {
            copy_directory(&entry.path(), &target)?;
        } else if kind.is_file() {
            fs::copy(entry.path(), target).map_err(|error| error.to_string())?;
        }
    }
    Ok(())
}

fn valid_asset_id(value: &str) -> bool {
    !value.is_empty()
        && value.len() <= 80
        && value
            .bytes()
            .all(|byte| byte.is_ascii_alphanumeric() || byte == b'-' || byte == b'_')
}

fn validate_asset_id(value: &str) -> Result<(), String> {
    if valid_asset_id(value) {
        Ok(())
    } else {
        Err("The imported project file identifier is invalid.".to_owned())
    }
}

fn asset_path(data_directory: &Path, id: &str) -> Result<PathBuf, String> {
    validate_asset_id(id)?;
    Ok(data_directory.join("assets").join(format!("{id}.zip")))
}

fn starting_directory(app: &AppHandle) -> PathBuf {
    app.path()
        .resolve("", BaseDirectory::Document)
        .ok()
        .filter(|path| path.is_dir())
        .unwrap_or_else(|| PathBuf::from("."))
}

fn show_main_window(app: &AppHandle) {
    if let Some(window) = app.get_webview_window("main") {
        if let Err(error) = window.show() {
            eprintln!("Could not show Cubeon Bench: {error}");
        }
    }
}

// Wine's cross-process WebView2 cursor handling (Wine bug 58922) drops the
// cursor when WebView2 calls SetCursor from its browser process. Setting the
// arrow cursor from the host thread first gives Wine a valid cursor to keep.
#[cfg(windows)]
fn prepare_wine_cursor() {
    use std::{ffi::c_void, ptr};
    #[link(name = "user32")]
    extern "system" {
        fn LoadCursorW(hinstance: *mut c_void, name: *const u16) -> *mut c_void;
        fn SetCursor(hcursor: *mut c_void) -> *mut c_void;
    }
    const IDC_ARROW: usize = 32512;
    let arrow = unsafe { LoadCursorW(ptr::null_mut(), IDC_ARROW as *const u16) };
    if !arrow.is_null() {
        unsafe {
            SetCursor(arrow);
        }
    }
}

#[cfg(not(windows))]
fn prepare_wine_cursor() {}

#[tauri::command]
fn get_projects_directory(store: State<'_, ProjectStore>) -> Result<Option<String>, String> {
    Ok(store.directory()?.map(|directory| display_path(&directory)))
}

#[tauri::command]
fn project_directory_has_workspace(
    path: String,
    store: State<'_, ProjectStore>,
) -> Result<bool, String> {
    let directory = PathBuf::from(path);
    if !store.is_staged_directory(&directory)? {
        return Err("Choose the project folder using Cubeon Bench's folder picker.".to_owned());
    }
    let directory = fs::canonicalize(directory).map_err(|error| error.to_string())?;
    Ok(ProjectStore::data_directory(&directory)
        .join("workspace.json")
        .is_file())
}

#[tauri::command]
async fn pick_projects_directory(
    app: AppHandle,
    store: State<'_, ProjectStore>,
) -> Result<Option<String>, String> {
    let initial = store.directory()?.unwrap_or_else(|| starting_directory(&app));
    let store = store.inner().clone();
    tauri::async_runtime::spawn_blocking(move || {
        let dialog = app
            .dialog()
            .file()
            .set_title("Choose a folder for Cubeon Bench projects")
            .set_directory(initial);
        #[cfg(any(windows, target_os = "macos"))]
        let dialog = if let Some(window) = app.get_webview_window("main") {
            dialog.set_parent(&window)
        } else {
            dialog
        };
        let Some(selected) = dialog.blocking_pick_folder() else {
            return Ok(None);
        };
        let selected = selected.into_path().map_err(|error| error.to_string())?;
        let selected = store.stage_directory(selected)?;
        Ok(Some(display_path(&selected)))
    })
    .await
    .map_err(|error| error.to_string())?
}

#[tauri::command]
async fn set_projects_directory(
    path: String,
    store: State<'_, ProjectStore>,
) -> Result<String, String> {
    let store = store.inner().clone();
    tauri::async_runtime::spawn_blocking(move || {
        let selected = store.take_staged_directory(Path::new(&path))?;
        store.set_directory(selected)
    })
    .await
    .map_err(|error| error.to_string())?
}

#[tauri::command]
async fn load_workspace(store: State<'_, ProjectStore>) -> Result<Option<Value>, String> {
    let Some(root) = store.directory()? else {
        return Ok(None);
    };
    let path = ProjectStore::data_directory(&root).join("workspace.json");
    tauri::async_runtime::spawn_blocking(move || {
        let bytes = match fs::read(path) {
            Ok(bytes) => bytes,
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => return Ok(None),
            Err(error) => return Err(error.to_string()),
        };
        serde_json::from_slice(&bytes)
            .map(Some)
            .map_err(|error| format!("The saved Cubeon Bench workspace is invalid: {error}"))
    })
    .await
    .map_err(|error| error.to_string())?
}

#[tauri::command]
async fn save_workspace(state: Value, store: State<'_, ProjectStore>) -> Result<(), String> {
    let bytes = serde_json::to_vec(&state).map_err(|error| error.to_string())?;
    let path = store.data_directory_for_current()?.join("workspace.json");
    tauri::async_runtime::spawn_blocking(move || atomic_write(&path, &bytes))
        .await
        .map_err(|error| error.to_string())?
}

#[tauri::command]
fn begin_asset_bundle(id: String, store: State<'_, ProjectStore>) -> Result<(), String> {
    store.begin_asset_write(&id)
}

#[tauri::command]
fn append_asset_bundle_chunk(
    id: String,
    chunk: Vec<u8>,
    store: State<'_, ProjectStore>,
) -> Result<(), String> {
    store.append_asset_write(&id, &chunk)
}

#[tauri::command]
fn finish_asset_bundle(id: String, store: State<'_, ProjectStore>) -> Result<(), String> {
    store.finish_asset_write(&id)
}

#[tauri::command]
fn cancel_asset_bundle(id: String, store: State<'_, ProjectStore>) -> Result<(), String> {
    store.cancel_asset_write(&id)
}

#[tauri::command]
async fn load_asset_bundle(id: String, store: State<'_, ProjectStore>) -> Result<Response, String> {
    let path = asset_path(&store.data_directory_for_current()?, &id)?;
    let bytes = tauri::async_runtime::spawn_blocking(move || fs::read(path))
        .await
        .map_err(|error| error.to_string())?
        .map_err(|error| {
            if error.kind() == std::io::ErrorKind::NotFound {
                "The imported project files are missing from the selected folder.".to_owned()
            } else {
                error.to_string()
            }
        })?;
    Ok(Response::new(bytes))
}

#[tauri::command]
async fn delete_asset_bundle(id: String, store: State<'_, ProjectStore>) -> Result<(), String> {
    let path = asset_path(&store.data_directory_for_current()?, &id)?;
    tauri::async_runtime::spawn_blocking(move || match fs::remove_file(path) {
        Ok(()) => Ok(()),
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => Ok(()),
        Err(error) => Err(error.to_string()),
    })
    .await
    .map_err(|error| error.to_string())?
}

#[tauri::command]
async fn clean_asset_bundles(
    keep: Vec<String>,
    store: State<'_, ProjectStore>,
) -> Result<(), String> {
    let directory = store.data_directory_for_current()?.join("assets");
    let mut retained = HashSet::new();
    for id in keep {
        validate_asset_id(&id)?;
        retained.insert(format!("{id}.zip"));
    }
    tauri::async_runtime::spawn_blocking(move || {
        if !directory.exists() {
            return Ok(());
        }
        for entry in fs::read_dir(directory).map_err(|error| error.to_string())? {
            let entry = entry.map_err(|error| error.to_string())?;
            if !entry
                .file_type()
                .map_err(|error| error.to_string())?
                .is_file()
            {
                continue;
            }
            if !retained.contains(&entry.file_name().to_string_lossy().into_owned()) {
                fs::remove_file(entry.path()).map_err(|error| error.to_string())?;
            }
        }
        Ok(())
    })
    .await
    .map_err(|error| error.to_string())?
}

// Export through the OS dialog; webview blob downloads differ across platforms.
#[tauri::command]
async fn save_export(app: AppHandle, name: String, bytes: Vec<u8>) -> Result<bool, String> {
    if name.is_empty() || name.contains(['/', '\\']) {
        return Err("Choose a valid export filename.".to_owned());
    }
    tauri::async_runtime::spawn_blocking(move || {
        let selected = app
            .dialog()
            .file()
            .set_title("Save Cubeon Bench export")
            .set_file_name(&name)
            .blocking_save_file();
        let Some(selected) = selected else {
            return Ok(false);
        };
        let path = selected.into_path().map_err(|error| error.to_string())?;
        atomic_write(&path, &bytes)?;
        Ok(true)
    })
    .await
    .map_err(|error| error.to_string())?
}

pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .setup(|app| {
            let config_directory = app.path().app_config_dir()?;
            fs::create_dir_all(&config_directory)?;
            let store = ProjectStore::new(config_directory.join("projects.json"));
            if let Some(directory) = store.directory()? {
                fs::create_dir_all(ProjectStore::data_directory(&directory))?;
            }
            app.manage(store);
            show_main_window(app.handle());
            prepare_wine_cursor();
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            save_export,
            get_projects_directory,
            project_directory_has_workspace,
            pick_projects_directory,
            set_projects_directory,
            load_workspace,
            save_workspace,
            begin_asset_bundle,
            append_asset_bundle_chunk,
            finish_asset_bundle,
            cancel_asset_bundle,
            load_asset_bundle,
            delete_asset_bundle,
            clean_asset_bundles
        ])
        .run(tauri::generate_context!())
        .expect("error while running Cubeon Bench desktop");
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn replacing_an_export_replaces_the_complete_file() {
        let folder = tempfile::tempdir().unwrap();
        let path = folder.path().join("pack.zip");
        atomic_write(&path, b"long original content").unwrap();
        atomic_write(&path, b"new").unwrap();
        assert_eq!(fs::read(path).unwrap(), b"new");
        assert_eq!(fs::read_dir(folder.path()).unwrap().count(), 1);
    }

    #[test]
    fn moving_workspace_copies_assets_and_preserves_the_original() {
        let root = tempfile::tempdir().unwrap();
        let original = root.path().join("original");
        let destination = root.path().join("destination");
        fs::create_dir_all(&original).unwrap();
        fs::create_dir_all(&destination).unwrap();
        let store = ProjectStore::new(root.path().join("settings.json"));
        store.set_directory(original.clone()).unwrap();
        let data = ProjectStore::data_directory(&original);
        atomic_write(&data.join("workspace.json"), br#"{"projects":[]}"#).unwrap();
        atomic_write(&data.join("assets/pack.zip"), b"binary pack").unwrap();
        store.set_directory(destination.clone()).unwrap();
        assert_eq!(
            fs::read(data.join("assets/pack.zip")).unwrap(),
            b"binary pack"
        );
        assert_eq!(
            fs::read(ProjectStore::data_directory(&destination).join("assets/pack.zip")).unwrap(),
            b"binary pack"
        );
        let reopened = ProjectStore::new(root.path().join("settings.json"));
        assert_eq!(
            reopened.directory().unwrap().unwrap(),
            fs::canonicalize(destination).unwrap()
        );
    }

    #[test]
    fn opening_existing_workspace_does_not_overwrite_it() {
        let root = tempfile::tempdir().unwrap();
        let original = root.path().join("original");
        let destination = root.path().join("existing");
        for folder in [&original, &destination] {
            fs::create_dir_all(folder).unwrap();
        }
        let store = ProjectStore::new(root.path().join("settings.json"));
        store.set_directory(original.clone()).unwrap();
        atomic_write(
            &ProjectStore::data_directory(&original).join("workspace.json"),
            b"original",
        )
        .unwrap();
        let existing = ProjectStore::data_directory(&destination).join("workspace.json");
        atomic_write(&existing, b"existing workspace").unwrap();
        store.set_directory(destination).unwrap();
        assert_eq!(fs::read(existing).unwrap(), b"existing workspace");
    }

    #[test]
    fn asset_ids_cannot_escape_the_workspace() {
        for id in [
            "",
            "../pack",
            "a/b",
            "a\\b",
            "/tmp/pack",
            "C:pack",
            "pack.zip",
        ] {
            assert!(validate_asset_id(id).is_err(), "accepted {id}");
        }
        assert!(validate_asset_id("p123-valid_ID").is_ok());
    }

    #[test]
    fn fresh_install_starts_without_a_project_folder() {
        let root = tempfile::tempdir().unwrap();
        let store = ProjectStore::new(root.path().join("projects.json"));
        assert_eq!(store.directory().unwrap(), None);
    }

    #[test]
    fn display_path_hides_windows_verbatim_prefix() {
        assert_eq!(
            display_path(Path::new(r"\\?\C:\Users\Maker\Projects")),
            r"C:\Users\Maker\Projects"
        );
        assert_eq!(
            display_path(Path::new(r"\\?\UNC\server\share\Projects")),
            r"\\server\share\Projects"
        );
        assert_eq!(display_path(Path::new("/tmp/projects")), "/tmp/projects");
    }
}
