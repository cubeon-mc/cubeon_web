#!/usr/bin/env python3
"""Review Bench downloads, announcements and the native webview bridge."""
import importlib.util
from pathlib import Path
import threading
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('bench_serve', ROOT / 'tools/serve.py')
serve = importlib.util.module_from_spec(spec)
spec.loader.exec_module(serve)


class Handler(serve.Handler):
    def log_message(self, *_):
        pass


def main():
    artifacts = Path('/tmp/cubeon-bench-desktop-review')
    artifacts.mkdir(exist_ok=True)
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}/cubeon-bench/'
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True, args=['--no-sandbox'])
            for width in (1440, 390):
                context = browser.new_context(viewport={'width': width, 'height': 950}, reduced_motion='reduce')
                page = context.new_page()
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                api_requests = []
                page.on('request', lambda request: api_requests.append(request.url) if 'api.github.com' in request.url else None)
                page.goto(base + 'downloads')
                hrefs = page.locator('[data-bench-download]').evaluate_all('(links)=>links.map(link=>link.href)')
                assert len(hrefs) == 3 and all('/bench-v0.1.0/Cubeon-Bench-' in href for href in hrefs), hrefs
                assert page.locator('[data-bench-download][aria-disabled="true"]').count() == 0
                assert page.locator('#desktopReleaseStatus').inner_text().startswith('Version 0.1.0')
                assert not api_requests, api_requests
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                page.screenshot(path=str(artifacts / f'downloads-{width}.png'), full_page=True)
                page.goto(base + 'landing')
                assert page.locator('a.desktop-announcement').is_visible()
                page.locator('a.desktop-announcement').click()
                page.wait_for_url(base + 'downloads')
                page.goto(base + 'workspace')
                page.wait_for_function('window.CB && window.CB.ready')
                page.evaluate('async()=>{await CB.ready;CB.D.set.calm=true;await enterApp({name:"Desktop maker"})}')
                assert page.locator('.workspace-desktop').is_visible()
                page.locator('[data-dismiss-desktop]').click()
                assert page.locator('.workspace-desktop').is_hidden()
                page.reload()
                page.wait_for_function('window.CB && window.CB.ready')
                assert page.locator('.workspace-desktop').is_hidden()
                assert not errors, errors
                context.close()
            freshContext = browser.new_context(viewport={'width': 1440, 'height': 950}, reduced_motion='reduce')
            freshContext.add_init_script('''
              window.nativeCalls=[];
              var calls = JSON.parse(sessionStorage.getItem('benchCalls') || '[]');
              window.__TAURI__={core:{invoke:async function(command,args){
                nativeCalls.push({command:command,args:args});
                sessionStorage.setItem('benchCalls', JSON.stringify(calls.concat(nativeCalls)));
                if(command==='get_projects_directory')return sessionStorage.getItem('benchFolder')||null;
                if(command==='pick_projects_directory')return '/fresh-folder';
                if(command==='project_directory_has_workspace')return false;
                if(command==='set_projects_directory'){sessionStorage.setItem('benchFolder',args.path);return args.path;}
                if(command==='load_workspace')return null;
                return null;
              }}};
            ''')
            freshPage = freshContext.new_page()
            freshErrors = []
            freshPage.on('pageerror', lambda error: freshErrors.append(str(error)))
            freshPage.goto(base + 'workspace.html')
            freshPage.wait_for_function('window.CB && window.CB.ready')
            assert freshPage.locator('#desktopFolderSetup').is_visible()
            assert freshPage.locator('#welcomeActions').is_hidden()
            assert freshPage.evaluate('nativeCalls.filter(call=>call.command==="pick_projects_directory").length') == 0
            assert freshPage.evaluate('document.documentElement.scrollWidth <= innerWidth')
            freshPage.screenshot(path=str(artifacts / 'desktop-first-run.png'), full_page=True)
            freshPage.locator('#desktopChooseFolder').click()
            freshPage.wait_for_function('window.CB && window.CB.ready && document.getElementById("desktopFolderSetup").hidden')
            assert freshPage.evaluate('sessionStorage.getItem("benchFolder")') == '/fresh-folder'
            assert freshPage.locator('#welcomeActions').is_visible()
            assert freshPage.locator('#guest').is_visible()
            freshCalls = freshPage.evaluate('JSON.parse(sessionStorage.getItem("benchCalls") || "[]")')
            freshCommands = [call['command'] for call in freshCalls]
            pickIndex = freshCommands.index('pick_projects_directory')
            setIndex = freshCommands.index('set_projects_directory')
            assert pickIndex < setIndex, freshCalls
            assert freshCalls[setIndex]['args'] == {'path': '/fresh-folder'}, freshCalls
            assert not freshErrors, freshErrors
            freshContext.close()
            context = browser.new_context(viewport={'width': 1440, 'height': 950})
            context.add_init_script('''
              window.nativeCalls=[];window.exportResult=true;
              var calls = JSON.parse(sessionStorage.getItem('benchCalls') || '[]');
              if(!sessionStorage.getItem('benchTestInit')){
                sessionStorage.setItem('benchTestInit','1');
                sessionStorage.setItem('benchFolder','/projects');
              }
              window.__TAURI__={core:{invoke:async function(command,args){
                nativeCalls.push({command:command,args:args});
                sessionStorage.setItem('benchCalls', JSON.stringify(calls.concat(nativeCalls)));
                if(command==='get_projects_directory')return sessionStorage.getItem('benchFolder');
                if(command==='pick_projects_directory')return sessionStorage.getItem('benchPicked');
                if(command==='project_directory_has_workspace')return false;
                if(command==='set_projects_directory'){sessionStorage.setItem('benchFolder',args.path);return args.path;}
                if(command==='load_workspace')return null;
                if(command==='save_export'){
                  if(exportResult==='error')throw new Error('Disk full');
                  return exportResult;
                }
                return null;
              }}};
            ''')
            page = context.new_page()
            workers = []
            page.on('request', lambda request: workers.append(request.url) if request.url.endswith('/sw.js') else None)
            page.goto(base + 'workspace.html')
            page.wait_for_function('window.CB && window.CB.ready')
            page.evaluate('async()=>{await CB.ready;await enterApp({name:"Desktop maker"})}')
            page.wait_for_function('document.querySelector("#connectionBadge").textContent.includes("Desktop")')
            assert page.locator('.workspace-desktop').is_hidden()
            assert page.locator('.editor-desktop-link').is_hidden()
            page.locator('#connectionBadge').click()
            assert page.locator('#desktopProjectFolder').is_visible()
            assert page.locator('#desktopProjectFolderPath').inner_text() == '/projects'
            assert page.locator('[data-settings="offline"]').is_hidden()
            assert not workers, workers
            assert page.evaluate('async()=>BenchArchive.download(new Blob(["pixels"]),"texture.png")') is True
            exported = page.evaluate('nativeCalls.filter(call=>call.command==="save_export").at(-1).args')
            assert exported == {'name': 'texture.png', 'bytes': list(b'pixels')}, exported
            page.evaluate('exportResult=false')
            assert page.evaluate('async()=>BenchArchive.download(new Blob(["pixels"]),"texture.png")') is False
            page.evaluate('exportResult="error"')
            assert page.evaluate('async()=>{try{await BenchArchive.download(new Blob(["pixels"]),"texture.png")}catch(error){return error.message}}') == 'Disk full'
            # Changing folders in Settings uses the in-app confirmation and applies the picker result.
            page.evaluate('sessionStorage.setItem("benchPicked", "/new-projects")')
            page.locator('#chooseDesktopProjectFolder').click()
            page.wait_for_selector('#appDialog[open]')
            page.locator('#appDialogAccept').click()
            page.wait_for_function('document.getElementById("desktopProjectFolderPath") && document.getElementById("desktopProjectFolderPath").textContent === "/new-projects"')
            assert page.evaluate('sessionStorage.getItem("benchFolder")') == '/new-projects'
            changeCalls = page.evaluate('JSON.parse(sessionStorage.getItem("benchCalls") || "[]")')
            assert [call for call in changeCalls if call['command'] == 'set_projects_directory'][-1]['args'] == {'path': '/new-projects'}, changeCalls
            page.screenshot(path=str(artifacts / 'desktop-settings.png'))
            context.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    print('PASS: desktop/mobile downloads, landing CTA, dismiss persistence, first-run folder button, folder change, native settings, offline mode, export bytes/cancel/error.')
    print('Screenshots:', artifacts)


if __name__ == '__main__':
    main()
