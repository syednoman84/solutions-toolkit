#!/usr/bin/env python3
"""
Script to update queueManagerUISettings.json across multiple repositories
for ticket SCS-3044 - Adding Velera Employee SSO Option
"""

import json
import subprocess
import sys
import os
from pathlib import Path


def run_command(cmd, cwd=None, check=True):
    """Execute a shell command and return the result."""
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            cwd=cwd,
            capture_output=True,
            text=True,
            check=check
        )
        return result.stdout.strip(), result.stderr.strip(), result.returncode
    except subprocess.CalledProcessError as e:
        print(f"Error executing command: {cmd}")
        print(f"Error: {e.stderr}")
        return None, e.stderr, e.returncode


def read_input_file(filename):
    """Read input file and return list of non-empty lines."""
    filepath = Path(__file__).parent / filename
    if not filepath.exists():
        print(f"Error: Input file '{filename}' not found at {filepath}")
        sys.exit(1)
    
    with open(filepath, 'r') as f:
        lines = [line.strip() for line in f if line.strip() and not line.strip().startswith('#')]
    return lines


def parse_config_file(lines):
    """Parse configuration file to extract global settings and repository list."""
    config = {
        'pr_title': None,
        'pr_description': None,
        'commit_message': None,
        'repos': []
    }
    
    for line in lines:
        # Check for named parameters
        if line.startswith('PR_TITLE='):
            config['pr_title'] = line.split('=', 1)[1].strip()
        elif line.startswith('PR_DESCRIPTION='):
            config['pr_description'] = line.split('=', 1)[1].strip()
        elif line.startswith('COMMIT_MESSAGE='):
            config['commit_message'] = line.split('=', 1)[1].strip()
        else:
            # Parse as repository configuration
            parts = line.split(',')
            if len(parts) == 4:
                repo_name = parts[0].strip()
                display_name = parts[1].strip()
                connection_name = parts[2].strip()
                url = parts[3].strip()
                config['repos'].append({
                    'name': repo_name,
                    'display_name': display_name,
                    'connection_name': connection_name,
                    'url': url
                })
            else:
                print(f"Warning: Skipping invalid line (expected 4 comma-separated values): {line}")
    
    # Validate required parameters
    if not config['pr_title']:
        print("Error: PR_TITLE not found in config file")
        sys.exit(1)
    if not config['pr_description']:
        print("Error: PR_DESCRIPTION not found in config file")
        sys.exit(1)
    if not config['commit_message']:
        print("Error: COMMIT_MESSAGE not found in config file")
        sys.exit(1)
    
    return config


def clone_or_update_repo(org_url, repo_name, work_dir):
    """Clone repository or update if already exists."""
    repo_path = work_dir / repo_name
    repo_url = f"{org_url}/{repo_name}.git"
    
    if repo_path.exists():
        print(f"Repository {repo_name} already exists, updating...")
        stdout, stderr, code = run_command("git fetch origin", cwd=repo_path)
        if code != 0:
            print(f"Warning: Failed to fetch updates for {repo_name}")
    else:
        print(f"Cloning {repo_name}...")
        stdout, stderr, code = run_command(f"gh repo clone {org_url}/{repo_name}", cwd=work_dir)
        if code != 0:
            print(f"Error: Failed to clone {repo_name}")
            return None
    
    return repo_path


def close_existing_pr(repo_path, branch_name):
    """Close any open PR associated with the branch."""
    print(f"Checking for existing PRs for branch {branch_name}...")
    
    # List PRs for this branch
    cmd = f"gh pr list --head {branch_name} --state open --json number,title"
    stdout, stderr, code = run_command(cmd, cwd=repo_path, check=False)
    
    if code == 0 and stdout and stdout != "[]":
        try:
            import json
            prs = json.loads(stdout)
            for pr in prs:
                pr_number = pr.get('number')
                pr_title = pr.get('title')
                print(f"Found open PR #{pr_number}: {pr_title}")
                print(f"Closing PR #{pr_number}...")
                close_cmd = f"gh pr close {pr_number} --comment 'Closing to recreate with updated changes'"
                close_stdout, close_stderr, close_code = run_command(close_cmd, cwd=repo_path, check=False)
                if close_code == 0:
                    print(f"✓ Successfully closed PR #{pr_number}")
                else:
                    print(f"Warning: Failed to close PR #{pr_number}: {close_stderr}")
        except Exception as e:
            print(f"Warning: Error processing PRs: {e}")
    else:
        print("No open PRs found for this branch")


def create_feature_branch(repo_path, branch_name):
    """Create and checkout feature branch from master."""
    print(f"Checking out master branch...")
    run_command("git checkout master", cwd=repo_path)
    run_command("git pull origin master", cwd=repo_path)
    
    # Check if feature branch exists on remote
    print(f"Checking if branch {branch_name} exists on remote...")
    stdout, stderr, code = run_command("git ls-remote --heads origin", cwd=repo_path)
    remote_branch_exists = f"refs/heads/{branch_name}" in stdout
    
    if remote_branch_exists:
        print(f"Branch {branch_name} exists on remote")
        # Close any associated PRs first
        close_existing_pr(repo_path, branch_name)
        
        # Delete remote branch
        print(f"Deleting remote branch {branch_name}...")
        run_command(f"git push origin --delete {branch_name}", cwd=repo_path, check=False)
        print(f"✓ Deleted remote branch {branch_name}")
    
    # Check if feature branch exists locally
    stdout, stderr, code = run_command("git branch --list", cwd=repo_path)
    branch_exists_locally = branch_name in stdout
    
    if branch_exists_locally:
        print(f"Deleting local branch {branch_name}...")
        run_command(f"git branch -D {branch_name}", cwd=repo_path, check=False)
    
    print(f"Creating fresh feature branch: {branch_name}")
    run_command(f"git checkout -b {branch_name}", cwd=repo_path)


def update_json_file(repo_path, display_name, connection_name, sso_url):
    """Update queueManagerUISettings.json with new SSO configuration."""
    json_file = repo_path / "app" / "template_vars" / "queueManagerUISettings.json"
    
    if not json_file.exists():
        print(f"Error: File not found at {json_file}")
        return False
    
    print(f"Reading {json_file}...")
    with open(json_file, 'r') as f:
        data = json.load(f)
    
    # Add to FEATURE_CONNECTIONS if not already present
    new_connection = {
        "allowUserCreation": True,
        "displayName": display_name,
        "name": connection_name
    }
    
    if "FEATURE_CONNECTIONS" not in data:
        data["FEATURE_CONNECTIONS"] = []
    
    # Check if already exists
    exists = any(conn.get("name") == connection_name for conn in data["FEATURE_CONNECTIONS"])
    if not exists:
        data["FEATURE_CONNECTIONS"].append(new_connection)
        print(f"Added new connection to FEATURE_CONNECTIONS (displayName: {display_name}, name: {connection_name})")
    else:
        print(f"Connection already exists in FEATURE_CONNECTIONS (name: {connection_name})")
    
    # Add to REACT_APP_IDP_AUTHORIZATION_URLS if not already present
    if "REACT_APP_IDP_AUTHORIZATION_URLS" not in data:
        data["REACT_APP_IDP_AUTHORIZATION_URLS"] = []
    
    # Check if already exists
    exists = any(auth.get("name") == display_name for auth in data["REACT_APP_IDP_AUTHORIZATION_URLS"])
    if not exists:
        # Calculate the next rank based on highest existing rank
        max_rank = 0
        for auth in data["REACT_APP_IDP_AUTHORIZATION_URLS"]:
            rank = auth.get("rank", 0)
            if rank > max_rank:
                max_rank = rank
        
        next_rank = max_rank + 1
        
        new_auth_url = {
            "name": display_name,
            "rank": next_rank,
            "url": sso_url
        }
        
        data["REACT_APP_IDP_AUTHORIZATION_URLS"].append(new_auth_url)
        print(f"Added new authorization URL to REACT_APP_IDP_AUTHORIZATION_URLS (name: {display_name}, rank: {next_rank})")
    else:
        print(f"Authorization URL already exists in REACT_APP_IDP_AUTHORIZATION_URLS (name: {display_name})")
    
    # Write back to file with proper formatting
    print(f"Writing updated configuration to {json_file}...")
    with open(json_file, 'w') as f:
        json.dump(data, f, indent=2)
        f.write('\n')  # Add trailing newline
    
    return True


def commit_and_push(repo_path, branch_name, commit_message):
    """Commit changes and push to remote."""
    print("Staging changes...")
    run_command("git add app/template_vars/queueManagerUISettings.json", cwd=repo_path)
    
    print("Committing changes...")
    run_command(f'git commit -m "{commit_message}"', cwd=repo_path, check=False)
    
    print(f"Pushing branch {branch_name} to remote...")
    stdout, stderr, code = run_command(f"git push -u origin {branch_name}", cwd=repo_path, check=False)
    
    if code != 0:
        print(f"Warning: Push may have failed or branch already exists remotely")
    
    return True


def create_pull_request(repo_path, branch_name, org_url, repo_name, pr_title, pr_description):
    """Create a pull request using gh CLI."""
    print("Creating pull request...")
    cmd = f'gh pr create --title "{pr_title}" --body "{pr_description}" --base master --head {branch_name}'
    stdout, stderr, code = run_command(cmd, cwd=repo_path, check=False)
    
    if code == 0:
        print(f"✓ Pull request created successfully!")
        print(f"  {stdout}")
    else:
        if "already exists" in stderr:
            print(f"Pull request already exists for this branch")
        else:
            print(f"Error creating pull request: {stderr}")
    
    return code == 0


def process_repository(org_url, repo_config, work_dir, branch_name, commit_message, pr_title, pr_description):
    """Process a single repository."""
    repo_name = repo_config['name']
    display_name = repo_config['display_name']
    connection_name = repo_config['connection_name']
    sso_url = repo_config['url']
    
    print(f"\n{'='*80}")
    print(f"Processing repository: {repo_name}")
    print(f"Display Name: {display_name}")
    print(f"Connection Name: {connection_name}")
    print(f"SSO URL: {sso_url}")
    print(f"{'='*80}\n")
    
    # Clone or update repository
    repo_path = clone_or_update_repo(org_url, repo_name, work_dir)
    if not repo_path:
        print(f"✗ Failed to clone/update {repo_name}")
        return False
    
    # Create feature branch
    create_feature_branch(repo_path, branch_name)
    
    # Update JSON file
    if not update_json_file(repo_path, display_name, connection_name, sso_url):
        print(f"✗ Failed to update JSON file for {repo_name}")
        return False
    
    # Commit and push
    commit_and_push(repo_path, branch_name, commit_message)
    
    # Create PR
    create_pull_request(repo_path, branch_name, org_url, repo_name, pr_title, pr_description)
    
    print(f"\n✓ Completed processing {repo_name}")
    return True


def main():
    """Main execution function."""
    print("SCS-3044: Adding Velera Employee SSO Option")
    print("=" * 80)
    
    # Configuration
    org_url = "https://git.shared.linearft.tools/odx-platform-configs"
    branch_name = "feature/SCS-3044"
    work_dir = Path(__file__).parent / "repos"
    
    # Create working directory
    work_dir.mkdir(exist_ok=True)
    
    # Read and parse configuration file
    print("\nReading configuration from repos_config.txt...")
    input_lines = read_input_file("repos_config.txt")
    
    if not input_lines:
        print("Error: No configuration found in repos_config.txt")
        sys.exit(1)
    
    # Parse configuration
    config = parse_config_file(input_lines)
    
    # Display global settings
    print("\nGlobal PR Settings:")
    print(f"  PR Title: {config['pr_title']}")
    print(f"  PR Description: {config['pr_description']}")
    print(f"  Commit Message: {config['commit_message']}")
    
    if not config['repos']:
        print("\nError: No valid repository configurations found")
        sys.exit(1)
    
    print(f"\nFound {len(config['repos'])} repositories to process:")
    for repo in config['repos']:
        print(f"  - {repo['name']}")
        print(f"    Display Name: {repo['display_name']}")
        print(f"    Connection Name: {repo['connection_name']}")
        print(f"    URL: {repo['url']}")
    
    # Process each repository
    success_count = 0
    failed_repos = []
    
    for repo_config in config['repos']:
        try:
            if process_repository(
                org_url, 
                repo_config, 
                work_dir, 
                branch_name,
                config['commit_message'],
                config['pr_title'],
                config['pr_description']
            ):
                success_count += 1
            else:
                failed_repos.append(repo_config['name'])
        except Exception as e:
            print(f"\n✗ Error processing {repo_config['name']}: {str(e)}")
            failed_repos.append(repo_config['name'])
    
    # Summary
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"Total repositories: {len(config['repos'])}")
    print(f"Successfully processed: {success_count}")
    print(f"Failed: {len(failed_repos)}")
    
    if failed_repos:
        print("\nFailed repositories:")
        for repo in failed_repos:
            print(f"  - {repo}")
    
    print("\n✓ Script execution completed!")


if __name__ == "__main__":
    main()
