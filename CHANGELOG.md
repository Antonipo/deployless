# Changelog

## [0.1.5] - 2026-05-02

### Added
- **Multiple API keys support** — `api_keys` now accepts a list of key dicts, each with `name`, `existing`, `plan`, and `enabled` fields. Generates separate `ApiKey{Name}`, `UsagePlan{Name}`, and `UsagePlanKey{Name}` CloudFormation resources. Each generated key gets its own Output entry (`ApiKeyId{Name}`).
- **Named usage plans** — new `usage_plans` dict allows defining multiple throttle/quota tiers (e.g. `premium`, `free`) and referencing them per key via `plan:`.
- **Key lifecycle management** — `enabled: false` disables a key (API Gateway returns 403) without removing it from CloudFormation. Remove the entry entirely to delete it permanently on the next deploy.
- **E34** — `api.usage_plans` defined without `api.api_keys`.
- **E35** — a plan in `api.usage_plans` is missing `rate`/`burst`, or has an invalid `quota`/`period`.
- **E36** — an entry in `api.api_keys` list is missing both `name` and `existing`.
- **E37** — an entry in `api.api_keys` list references a `plan` not defined in `api.usage_plans`.

### Fixed
- Removed deprecated `StageKeys` property from `AWS::ApiGateway::ApiKey` resources in the list form. Key-to-stage association is handled exclusively via `UsagePlan` + `UsagePlanKey`. Legacy form (`api_keys: true/string`) is unchanged.
- `api.usage_plan` without `api.api_keys` no longer silently creates an orphaned `UsagePlan` with no key attached (caught by E34).
- **`DependsOn` used wrong SAM stage logical ID** — the generated stage reference was `ApiDevStage` (using `capitalize()`) but SAM generates `ApidevStage` (lowercase stage name). The incorrect ID caused `Template format error: Unresolved resource dependencies [ApiDevStage]` on fresh deployments with the list form. `ApiKey` resources in the list form also had a spurious `DependsOn` removed (they have no direct stage reference; the `UsagePlanKey` chain handles ordering).
- **UsagePlan race condition on fresh deploys** — `AWS::ApiGateway::UsagePlan` now correctly declares `DependsOn: ApidevStage` (the SAM-generated stage logical ID). Without this, CloudFormation could start creating the `UsagePlan` while the stage was still `CREATE_IN_PROGRESS`, resulting in `API Stage not found: {id}:dev`.
- **API keys broke CORS preflight** — `ApiKeyRequired: true` was being set on the global `Auth` block of `AWS::Serverless::Api`, which caused SAM to apply the restriction to the auto-generated `OPTIONS` methods for CORS. Browsers cannot send `x-api-key` in preflight requests, so all cross-origin requests failed with a CORS error before reaching Lambda. The fix moves `ApiKeyRequired: true` to individual endpoint events, so `OPTIONS` preflight requests are never key-gated. No change required in `deployless.yaml`.

### Changed
- Backward compatible: `api_keys: true`, `api_keys: "key-id"`, and `usage_plan:` continue to work exactly as before with identical CloudFormation resource names (`ApiKey`, `UsagePlan`, `UsagePlanKey`).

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
