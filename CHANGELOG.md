# Changelog

## [0.1.4] - 2026-04-15

### Fixed
- Feature stub `__init__.py` now includes `__getattr__` so `from app.features.X import bp` imports succeed when `create_app()` runs in a Lambda that only owns one feature. Previously the empty `__init__.py` caused an `ImportError`, which triggered the manual bootstrap path and skipped `register_error_handlers`, returning a generic HTML 500 instead of the app's custom error responses.

## [0.1.3] - 2026-03-28

### Fixed
- Fix E11 validation code collision — duplicate route detection now uses E33
- Fix incorrect `SecureString` reference in docs (secrets use `String` type in SSM)
- Fix `shared_resource` dead code in runtime stub
- Fix false limitations in README (feature tree is fully copied, `app.shared` imports work without changes)

### Added
- Document missing validation codes E05–E10
- Document `--verbose` flag for `deploy` command
- Document `--stage` flag behavior (API Gateway StageName, APP_STAGE env var, samconfig prefix)
- Document flexible entry point discovery (`routes.py`, screaming architecture, custom names)
- Document expected project structure with key rules
- Document auto-detection rules for shared resources (import required)
- Add uv installation option

### Changed
- Update all resource examples to reflect auto-detection (no manual `resources={}` or `policies=[]` needed for default `crud` permissions)
- Update KMS documentation — remove false claim that manual policies are required
- Simplify Installation section

## [0.1.2] - 2026-03-23

### Fixed
- Tags now propagate to all resources (Lambda, DynamoDB, S3, SQS, KMS)
- DynamoDB always generates `AWS::DynamoDB::Table` (removed `SimpleTable`)

## [0.1.1] - 2026-03-22

Initial PyPI release.
