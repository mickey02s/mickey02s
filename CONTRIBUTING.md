# Contributing

This is a personal profile repository; suggestions and bug reports are welcome via issues.

- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/)
  (`feat:`, `fix:`, `docs:`, `chore:`, `ci:`, `test:`).
- Edit `config/README.template.md` and `config/*.json`, never the generated `README.md` or `assets/`.
- Before opening a pull request:

  ```bash
  python3 -m unittest discover -s tests -t .
  python3 scripts/refresh.py --offline
  python3 scripts/validate_assets.py
  ```

- Do not add fabricated statistics, third-party image endpoints, or private information.
- Tests use synthetic fixtures only (`tests/fixtures`); never add real API responses.
