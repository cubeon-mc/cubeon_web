[Cubeon website](../README.md) / Documentation

# Cubeon web documentation

Backend, website and delivery references. Launcher-side paths such as
`cubeon/...` refer to the separate
[cubeon_launcher](https://github.com/cubeon-dev/cubeon_launcher) repository;
client paths refer to
[cubeon_client](https://github.com/cubeon-dev/cubeon_client).

## Development

- [Website Doctor](development/website-doctor.md): Groq/Kilo setup and log-transfer contracts.
- [Website SEO](development/website-seo.md): crawl files, canonical URLs and Search Console setup.
- [Neon cosmetics store](development/cosmetics-store.md): sample, owner uploads and public downloads.
- [Client delivery](development/client-delivery.md): Neon client releases and instance downloads.
- [Rust delivery](development/rust-delivery.md): chunked runtime and source archives.

## Architecture and protocols

- [Infrastructure](architecture/infrastructure.md): hosted services and their ownership.
- [Skins and capes](protocols/skins-api.md)
- [Invite codes](protocols/invites-api.md)
- [Friends WebSocket](protocols/friends-api.md)
- [Worker deployment](../worker/README.md)

## Records

- [CustomSkinLoader verified facts](decisions/customskinloader-verified-facts.md)
- [Skin identity workflow](decisions/skins-identity-workflow.md)
- [FPS benchmark, 2026-10-15](performance/fps-benchmark-2026-10-15.md)

When behavior changes, update its guide and the relevant protocol reference.
Keep dated investigations intact rather than rewriting their conclusions.
