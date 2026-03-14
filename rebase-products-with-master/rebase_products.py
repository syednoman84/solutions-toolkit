#!/usr/bin/env python3
"""
Script to automate rebasing product branches with master.
Reads repository URL from input file and processes all products.
"""

import os
import sys
import subprocess
import re
from pathlib import Path
from typing import List, Tuple, Optional


class ProductRebaseManager:
    def __init__(self, repo_url: str, work_dir: str = "./work"):
        self.repo_url = repo_url
        self.work_dir = Path(work_dir)
        self.repo_name = self._extract_repo_name(repo_url)
        self.repo_path = self.work_dir / self.repo_name
        self.failed_products = []
        self.successful_products = []
        
    def _extract_repo_name(self, url: str) -> str:
        """Extract repository name from URL."""
        return url.rstrip('/').split('/')[-1].replace('.git', '')
    
    def _run_command(self, cmd: str, cwd: Optional[Path] = None) -> Tuple[bool, str]:
        """Execute shell command and return success status and output."""
        try:
            result = subprocess.run(
                cmd,
                shell=True,
                cwd=cwd or self.repo_path,
                capture_output=True,
                text=True,
                timeout=300
            )
            return result.returncode == 0, result.stdout + result.stderr
        except subprocess.TimeoutExpired:
            return False, "Command timed out"
        except Exception as e:
            return False, str(e)
    
    def clone_or_update_repo(self) -> bool:
        """Clone repository if not exists, otherwise update it."""
        print(f"\n{'='*60}")
        print(f"Repository: {self.repo_url}")
        print(f"{'='*60}\n")
        
        self.work_dir.mkdir(parents=True, exist_ok=True)
        
        if self.repo_path.exists():
            print(f"Repository already exists at {self.repo_path}")
            print("Fetching latest changes...")
            success, output = self._run_command("git fetch --all")
            if not success:
                print(f"Warning: Failed to fetch: {output}")
            return True
        else:
            print(f"Cloning repository to {self.repo_path}...")
            success, output = self._run_command(
                f"git clone {self.repo_url} {self.repo_name}",
                cwd=self.work_dir
            )
            if not success:
                print(f"Error cloning repository: {output}")
                return False
            print("Repository cloned successfully")
            return True
    
    def get_product_ids(self) -> List[str]:
        """Get list of product UUIDs from master branch product directory."""
        print("\nSearching for products in master branch...")
        
        # Ensure we're on master and up to date
        self._run_command("git checkout master")
        self._run_command("git pull origin master")
        
        product_dir = self.repo_path / "product"
        if not product_dir.exists():
            print(f"Warning: Product directory not found at {product_dir}")
            return []
        
        # UUID pattern: 8-4-4-4-12 hex digits
        uuid_pattern = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$')
        
        products = [
            d.name for d in product_dir.iterdir()
            if d.is_dir() and uuid_pattern.match(d.name)
        ]
        
        print(f"Found {len(products)} products")
        return sorted(products)
    
    def find_pending_changes_branch(self, product_id: str) -> Optional[str]:
        """Find the most recent pending-changes branch for a product."""
        cmd = (
            f'git branch -a --sort=-committerdate | '
            f'grep "remotes/origin/product/{product_id}" | '
            f'grep "pending-changes" | head -n 1'
        )
        success, output = self._run_command(cmd)
        
        if not success or not output.strip():
            return None
        
        # Extract branch name (remove leading spaces and "remotes/origin/")
        branch = output.strip().replace("remotes/origin/", "")
        return branch if branch else None
    
    def rebase_product(self, product_id: str) -> bool:
        """Rebase a single product's pending-changes branch with master."""
        print(f"\n{'─'*60}")
        print(f"Processing product: {product_id}")
        print(f"{'─'*60}")
        
        # Fetch latest changes
        print("Fetching latest changes...")
        self._run_command("git fetch")
        
        # Find pending-changes branch
        branch = self.find_pending_changes_branch(product_id)
        
        if not branch:
            print(f"⚠️  No pending-changes branch found, skipping (using master)")
            return True
        
        print(f"Found branch: {branch}")
        
        # Checkout master and update
        print("Checking out master...")
        success, output = self._run_command("git checkout master")
        if not success:
            print(f"❌ Failed to checkout master: {output}")
            return False
        
        print("Pulling latest master...")
        success, output = self._run_command("git pull origin master")
        if not success:
            print(f"❌ Failed to pull master: {output}")
            return False
        
        # Checkout pending-changes branch
        print(f"Checking out branch: {branch}")
        success, output = self._run_command(f"git checkout {branch}")
        if not success:
            print(f"❌ Failed to checkout branch: {output}")
            return False
        
        # Rebase with master
        print("Rebasing with master...")
        success, output = self._run_command("git rebase master")
        
        if not success:
            print(f"❌ Rebase failed!")
            print(f"Output: {output}")
            # Abort the rebase
            self._run_command("git rebase --abort")
            return False
        
        print("✅ Rebase successful!")
        
        # Push with force-with-lease
        print("Pushing changes...")
        success, output = self._run_command("git push --force-with-lease")
        
        if not success:
            print(f"⚠️  Push failed: {output}")
            return False
        
        print("✅ Push successful!")
        return True
    
    def process_all_products(self):
        """Process all products in the repository."""
        if not self.clone_or_update_repo():
            print("Failed to setup repository")
            return
        
        products = self.get_product_ids()
        
        if not products:
            print("\nNo products found to process")
            return
        
        print(f"\n{'='*60}")
        print(f"Starting rebase process for {len(products)} products")
        print(f"{'='*60}")
        
        for i, product_id in enumerate(products, 1):
            print(f"\n[{i}/{len(products)}]")
            
            try:
                if self.rebase_product(product_id):
                    self.successful_products.append(product_id)
                else:
                    self.failed_products.append(product_id)
            except Exception as e:
                print(f"❌ Unexpected error: {e}")
                self.failed_products.append(product_id)
        
        self.print_summary()
    
    def print_summary(self):
        """Print summary of rebase operations."""
        print(f"\n{'='*60}")
        print("REBASE SUMMARY")
        print(f"{'='*60}")
        print(f"Total products processed: {len(self.successful_products) + len(self.failed_products)}")
        print(f"✅ Successful: {len(self.successful_products)}")
        print(f"❌ Failed: {len(self.failed_products)}")
        
        if self.failed_products:
            print(f"\n{'─'*60}")
            print("Failed Products:")
            print(f"{'─'*60}")
            for product_id in self.failed_products:
                print(f"  • {product_id}")
        
        print(f"\n{'='*60}\n")


def main():
    if len(sys.argv) < 2:
        print("Usage: python rebase_products.py <input_file>")
        print("\nInput file should contain repository URL on the first line")
        sys.exit(1)
    
    input_file = sys.argv[1]
    
    if not os.path.exists(input_file):
        print(f"Error: Input file '{input_file}' not found")
        sys.exit(1)
    
    # Read repository URL from input file
    with open(input_file, 'r') as f:
        repo_url = f.readline().strip()
    
    if not repo_url:
        print("Error: No repository URL found in input file")
        sys.exit(1)
    
    print(f"Repository URL: {repo_url}")
    
    # Create manager and process products
    manager = ProductRebaseManager(repo_url)
    manager.process_all_products()


if __name__ == "__main__":
    main()
