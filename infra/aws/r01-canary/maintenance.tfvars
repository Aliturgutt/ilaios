# Select explicitly with -var-file=maintenance.tfvars.
# Supply the exact approved existing image, allowlist, certificate and secret
# references separately; this file grants neither spend nor apply authority.
enable_canary      = true
maintenance_paused = true
release_state      = "PRODUCTION"
desired_count      = 0
