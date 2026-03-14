# SCS-3044: Adding Valera Employee SSO Option

This script automates the process of adding Valera Employee SSO configuration across multiple repositories.

## What it does

For each repository specified in the configuration file, the script will:

1. Clone or update the repository from `https://git.shared.linearft.tools/odx-platform-configs`
2. Checkout the `master` branch and create a feature branch `feature/SCS-3044`
3. Update `app/template_vars/queueManagerUISettings.json` with:
   - New connection in `FEATURE_CONNECTIONS` array:
     ```json
     {
       "allowUserCreation": true,
       "displayName": "<display_name from config>",
       "name": "<connection_name from config>"
     }
     ```
   - New authorization URL in `REACT_APP_IDP_AUTHORIZATION_URLS` array:
     ```json
     {
       "name": "<display_name from config>",
       "rank": <auto-calculated based on existing entries>,
       "url": "<sso_url from config>"
     }
     ```
4. Commit the changes with message from config file
5. Push the feature branch to remote
6. Create a pull request with title and description from config file

## Prerequisites

- Python 3.6 or higher
- GitHub CLI (`gh`) installed and authenticated
- Access to the `odx-platform-configs` organization repositories

## Setup

1. Edit `repos_config.txt` with the following structure:

   **Global PR Settings (required):**
   ```
   PR_TITLE=Your PR title here
   PR_DESCRIPTION=Your PR description here
   COMMIT_MESSAGE=Your commit message here
   ```

   **Repository configurations (one per line):**
   ```
   repository_name, display_name, connection_name, sso_url
   ```

   **Complete Example:**
   ```
   PR_TITLE=Adding Velera Employee SSO Option
   PR_DESCRIPTION=This PR adds Velera Employee SSO configuration to queueManagerUISettings.json as part of SCS-3044.
   COMMIT_MESSAGE=Adding Velera Employee SSO Option
   
   ODXP-DPLOY--odx-config-uoi-deploy, Valera Employee, SerProd1-vla-SAMLAD, /oauth2/authorization/connection7
   ODXP-DPLOY--tenant-config-staging, Valera Employee, SerProd1-vla-SAMLAD, /oauth2/authorization/connection7
   ODXP-DPLOY--tenant-config-dev, Another Display Name, SerProd1-another-SAMLAD, /oauth2/authorization/connection8
   ```

   Where:
   - **PR_TITLE**: Title for all pull requests
   - **PR_DESCRIPTION**: Description for all pull requests
   - **COMMIT_MESSAGE**: Commit message for all commits
   - `repository_name`: The name of the repository (not the full URL)
   - `display_name`: Used for both `displayName` in FEATURE_CONNECTIONS and `name` in REACT_APP_IDP_AUTHORIZATION_URLS
   - `connection_name`: Used for `name` in FEATURE_CONNECTIONS
   - `sso_url`: The authorization URL path

2. Make sure the script is executable:
   ```bash
   chmod +x update_repos.py
   ```

## Usage

Run the script:

```bash
python3 update_repos.py
```

Or if you made it executable:

```bash
./update_repos.py
```

## Output

The script will:
- Create a `repos` subdirectory where it clones repositories
- Display progress for each repository
- Show a summary at the end with success/failure counts

## Notes

- The script checks if entries already exist before adding them to avoid duplicates
- If a feature branch already exists, it will checkout the existing branch
- If a PR already exists, it will skip PR creation for that repository
- All cloned repositories are stored in the `repos/` subdirectory for reuse

## Troubleshooting

If you encounter authentication issues:
```bash
gh auth login
```

If you need to re-run for a specific repository, you can manually delete it from the `repos/` directory.
