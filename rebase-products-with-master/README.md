# Product Rebase Automation Script

This script automates the process of rebasing product branches with the master branch.

## Features

- Reads repository URL from an input text file
- Discovers all product UUIDs from the `product/` directory in master branch
- For each product:
  - Finds the most recent `pending-changes` branch
  - Rebases it with master
  - Pushes changes with `--force-with-lease`
  - Handles rebase failures gracefully and continues with next product
- Provides detailed summary of successful and failed rebases

## Requirements

- Python 3.6+
- Git installed and configured
- Appropriate access rights to the repository

## Usage

1. Create an input file with your repository URL:
   ```bash
   echo "https://github.com/your-org/your-repo.git" > repo_input.txt
   ```

2. Run the script:
   ```bash
   python rebase_products.py repo_input.txt
   ```

3. The script will:
   - Clone the repository (or use existing clone in `./work` directory)
   - Find all product UUIDs
   - Process each product's pending-changes branch
   - Display progress and results

## Output

The script provides:
- Real-time progress for each product
- Success/failure status with details
- Final summary showing:
  - Total products processed
  - Number of successful rebases
  - Number of failed rebases
  - List of failed product IDs

## Example Output

```
============================================================
Repository: https://github.com/your-org/your-repo.git
============================================================

Cloning repository to ./work/your-repo...
Repository cloned successfully

Searching for products in master branch...
Found 15 products

============================================================
Starting rebase process for 15 products
============================================================

[1/15]
────────────────────────────────────────────────────────────
Processing product: 0c526320-9b0a-409f-95e6-6b59e466776e
────────────────────────────────────────────────────────────
Fetching latest changes...
Found branch: product/0c526320-9b0a-409f-95e6-6b59e466776e/pending-changes/abc123
Checking out master...
Pulling latest master...
Checking out branch: product/0c526320-9b0a-409f-95e6-6b59e466776e/pending-changes/abc123
Rebasing with master...
✅ Rebase successful!
Pushing changes...
✅ Push successful!

...

============================================================
REBASE SUMMARY
============================================================
Total products processed: 15
✅ Successful: 13
❌ Failed: 2

────────────────────────────────────────────────────────────
Failed Products:
────────────────────────────────────────────────────────────
  • 281443ef-9923-4cf9-93f2-e4ecf1b37c74
  • 4b8dfe71-568f-4ad4-b982-9534615ae612

============================================================
```

## How It Works

The script follows this workflow for each product:

1. `git fetch` - Get latest remote changes
2. Find pending-changes branch using:
   ```bash
   git branch -a --sort=-committerdate | 
   grep "remotes/origin/product/$product" | 
   grep "pending-changes" | head -n 1
   ```
3. `git checkout master` - Switch to master
4. `git pull origin master` - Update master
5. `git checkout <pending-changes-branch>` - Switch to product branch
6. `git rebase master` - Rebase with master
7. If successful: `git push --force-with-lease` - Push changes
8. If failed: `git rebase --abort` and continue to next product

## Notes

- The script creates a `./work` directory to clone/manage repositories
- Failed rebases are automatically aborted to keep the repository clean
- Products without pending-changes branches are skipped
- The script uses `--force-with-lease` for safer force pushing
