#!/usr/bin/env python3
from flask import Flask, render_template, request, jsonify
import subprocess
import os
from pathlib import Path

app = Flask(__name__)
BASE_DIR = Path(__file__).parent.parent
PARAMS_FILE = BASE_DIR / 'params' / 'params.txt'
SCRIPTS_DIR = BASE_DIR / 'scripts'
RESULTS_DIR = BASE_DIR / 'results'

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/add-products')
def add_products():
    return render_template('add_products.html')

@app.route('/disable-products')
def disable_products():
    return render_template('disable_products.html')

@app.route('/add-sso-connection')
def add_sso_connection():
    return render_template('add_sso_connection.html')

@app.route('/api/load-params', methods=['GET'])
def load_params():
    if not PARAMS_FILE.exists():
        return jsonify({'error': 'params.txt not found'}), 404
    
    with open(PARAMS_FILE) as f:
        lines = f.readlines()
    
    params = {}
    products = []
    
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        if '=' in stripped:
            key, value = stripped.split('=', 1)
            key = key.strip()
            value = value.strip()
            
            if '_Product_' in key:
                parts = key.split('_Product_')
                product_type = parts[0]
                products.append({'type': product_type, 'name': value})
            else:
                params[key] = value
    
    return jsonify({'params': params, 'products': products})

@app.route('/api/save-params', methods=['POST'])
def save_params():
    data = request.json
    
    # Read existing params.txt
    if PARAMS_FILE.exists():
        with open(PARAMS_FILE) as f:
            lines = f.readlines()
    else:
        return jsonify({'error': 'params.txt not found'}), 404
    
    # Set workingDirectory to results
    results_dir = str(RESULTS_DIR)
    
    # Update specific values
    updated_lines = []
    products_line_index = -1
    
    for i, line in enumerate(lines):
        stripped = line.strip()
        
        # Track where to insert products
        if stripped == '# List of Products to be created':
            products_line_index = i
            updated_lines.append(line)
            continue
        
        # Skip existing product lines (will be replaced)
        if products_line_index != -1 and '_Product_' in line and '=' in line:
            continue
        
        # Update specific parameters
        if '=' in line and not line.strip().startswith('#'):
            key = line.split('=')[0].strip()
            if key == 'destination_repo_github_url':
                updated_lines.append(f"{key}={data['destRepo']}\n")
            elif key == 'tenant-domain':
                updated_lines.append(f"{key}={data['tenantDomain']}\n")
            elif key == 'tenant-id':
                updated_lines.append(f"{key}={data['tenantId']}\n")
            elif key == 'template_vars_tag':
                updated_lines.append(f"{key}={data['templateTag']}\n")
            elif key == 'pr_title':
                updated_lines.append(f"{key}={data['prTitle']}\n")
            elif key == 'branchName':
                updated_lines.append(f"{key}={data['branchName']}\n")
            elif key == 'workingDirectory':
                # Override workingDirectory to results
                updated_lines.append(f"{key}={results_dir}\n")
            else:
                updated_lines.append(line)
        else:
            updated_lines.append(line)
    
    # Insert products after "# List of Products to be created"
    if products_line_index != -1:
        product_counts = {}
        product_lines = []
        
        for product in data['products']:
            ptype = product['type']
            if ptype not in product_counts:
                product_counts[ptype] = 0
            product_counts[ptype] += 1
            product_lines.append(f"{ptype}_Product_{product_counts[ptype]}={product['name']}\n")
        
        # Insert products right after the comment line
        updated_lines = (
            updated_lines[:products_line_index + 1] + 
            product_lines + 
            ['\n'] +
            updated_lines[products_line_index + 1:]
        )
    
    with open(PARAMS_FILE, 'w') as f:
        f.writelines(updated_lines)
    
    return jsonify({'success': True, 'workdir': results_dir})

@app.route('/api/run-setup', methods=['POST'])
def run_setup():
    script = SCRIPTS_DIR / 'PCM_Tenants_Configs_Setup.py'
    if not script.exists():
        return jsonify({'error': 'Setup script not found'}), 404
    
    try:
        result = subprocess.run(
            ['python3', str(script)],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
            timeout=300
        )
        return jsonify({
            'stdout': result.stdout,
            'stderr': result.stderr,
            'returncode': result.returncode
        })
    except subprocess.TimeoutExpired:
        return jsonify({'error': 'Script execution timed out'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/validate/<script_type>', methods=['POST'])
def validate(script_type):
    script_map = {
        'template_vars': 'validate_template_vars.py',
        'env_files': 'validate_env_files.py',
        'summary': 'print_products_summary.py'
    }
    
    script_name = script_map.get(script_type)
    if not script_name:
        return jsonify({'error': 'Invalid script type'}), 400
    
    script = SCRIPTS_DIR / script_name
    if not script.exists():
        return jsonify({'error': f'{script_name} not found'}), 404
    
    try:
        result = subprocess.run(
            ['python3', str(script)],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
            timeout=60
        )
        return jsonify({
            'stdout': result.stdout,
            'stderr': result.stderr,
            'returncode': result.returncode
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/add-products/load-params', methods=['GET'])
def add_products_load_params():
    if not PARAMS_FILE.exists():
        return jsonify({'error': 'params.txt not found'}), 404

    with open(PARAMS_FILE) as f:
        lines = f.readlines()

    params = {}
    products = []

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        if '=' in stripped:
            key, value = stripped.split('=', 1)
            key = key.strip()
            value = value.strip()
            if '_Product_' in key:
                parts = key.split('_Product_')
                product_type = parts[0]
                products.append({'type': product_type, 'name': value})
            else:
                params[key] = value

    return jsonify({'params': params, 'products': products})

@app.route('/api/add-products/save-params', methods=['POST'])
def add_products_save_params():
    data = request.json

    if not PARAMS_FILE.exists():
        return jsonify({'error': 'params.txt not found'}), 404

    with open(PARAMS_FILE) as f:
        lines = f.readlines()

    results_dir = str(RESULTS_DIR)
    updated_lines = []
    products_line_index = -1

    for i, line in enumerate(lines):
        stripped = line.strip()

        if stripped == '# List of Products to be created':
            products_line_index = i
            updated_lines.append(line)
            continue

        # Skip existing product lines (will be replaced)
        if products_line_index != -1 and '_Product_' in line and '=' in line:
            continue

        if '=' in line and not line.strip().startswith('#'):
            key = line.split('=')[0].strip()
            if key == 'destination_repo_github_url':
                updated_lines.append(f"{key}={data['destRepo']}\n")
            elif key == 'template_vars_tag':
                updated_lines.append(f"{key}={data['templateTag']}\n")
            elif key == 'pr_title':
                updated_lines.append(f"{key}={data['prTitle']}\n")
            elif key == 'branchName':
                updated_lines.append(f"{key}={data['branchName']}\n")
            elif key == 'workingDirectory':
                updated_lines.append(f"{key}={results_dir}\n")
            else:
                updated_lines.append(line)
        else:
            updated_lines.append(line)

    # Insert products after "# List of Products to be created"
    if products_line_index != -1:
        product_counts = {}
        product_lines = []
        for product in data['products']:
            ptype = product['type']
            if ptype not in product_counts:
                product_counts[ptype] = 0
            product_counts[ptype] += 1
            product_lines.append(f"{ptype}_Product_{product_counts[ptype]}={product['name']}\n")

        updated_lines = (
            updated_lines[:products_line_index + 1] +
            product_lines +
            ['\n'] +
            updated_lines[products_line_index + 1:]
        )

    with open(PARAMS_FILE, 'w') as f:
        f.writelines(updated_lines)

    return jsonify({'success': True, 'workdir': results_dir})

@app.route('/api/add-products/run', methods=['POST'])
def add_products_run():
    script = SCRIPTS_DIR / 'PCM_Add_Products_Existing_Tenant.py'
    if not script.exists():
        return jsonify({'error': 'Add products script not found'}), 404

    try:
        result = subprocess.run(
            ['python3', str(script)],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
            timeout=300
        )
        return jsonify({
            'stdout': result.stdout,
            'stderr': result.stderr,
            'returncode': result.returncode
        })
    except subprocess.TimeoutExpired:
        return jsonify({'error': 'Script execution timed out'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/disable-products/save-params', methods=['POST'])
def disable_products_save_params():
    data = request.json

    if not PARAMS_FILE.exists():
        return jsonify({'error': 'params.txt not found'}), 404

    with open(PARAMS_FILE) as f:
        lines = f.readlines()

    results_dir = str(RESULTS_DIR)
    updated_lines = []
    products_line_index = -1

    for i, line in enumerate(lines):
        stripped = line.strip()

        if stripped == '# List of Products to be created':
            products_line_index = i
            updated_lines.append(line)
            continue

        # Skip existing product lines and disable product lines (will be replaced)
        if products_line_index != -1 and ('_Product_' in line or 'Disable_Product_' in line) and '=' in line:
            continue

        if '=' in line and not line.strip().startswith('#'):
            key = line.split('=')[0].strip()
            if key == 'destination_repo_github_url':
                updated_lines.append(f"{key}={data['destRepo']}\n")
            elif key == 'pr_title':
                updated_lines.append(f"{key}={data['prTitle']}\n")
            elif key == 'branchName':
                updated_lines.append(f"{key}={data['branchName']}\n")
            elif key == 'workingDirectory':
                updated_lines.append(f"{key}={results_dir}\n")
            else:
                updated_lines.append(line)
        else:
            updated_lines.append(line)

    # Insert disable product IDs after "# List of Products to be created"
    if products_line_index != -1:
        product_lines = []
        for idx, pid in enumerate(data['productIds'], 1):
            product_lines.append(f"Disable_Product_{idx}={pid}\n")

        updated_lines = (
            updated_lines[:products_line_index + 1] +
            product_lines +
            ['\n'] +
            updated_lines[products_line_index + 1:]
        )

    with open(PARAMS_FILE, 'w') as f:
        f.writelines(updated_lines)

    return jsonify({'success': True, 'workdir': results_dir})

@app.route('/api/disable-products/run', methods=['POST'])
def disable_products_run():
    script = SCRIPTS_DIR / 'PCM_Disable_Products_Existing_Tenant.py'
    if not script.exists():
        return jsonify({'error': 'Disable products script not found'}), 404

    try:
        result = subprocess.run(
            ['python3', str(script)],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
            timeout=300
        )
        return jsonify({
            'stdout': result.stdout,
            'stderr': result.stderr,
            'returncode': result.returncode
        })
    except subprocess.TimeoutExpired:
        return jsonify({'error': 'Script execution timed out'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/sso-connection/save-params', methods=['POST'])
def sso_connection_save_params():
    data = request.json

    if not PARAMS_FILE.exists():
        return jsonify({'error': 'params.txt not found'}), 404

    with open(PARAMS_FILE) as f:
        lines = f.readlines()

    results_dir = str(RESULTS_DIR)
    updated_lines = []
    products_line_index = -1

    for i, line in enumerate(lines):
        stripped = line.strip()

        if stripped == '# List of Products to be created':
            products_line_index = i
            updated_lines.append(line)
            continue

        # Skip existing product lines, disable lines, and SSO lines (will be replaced)
        if products_line_index != -1 and ('_Product_' in line or 'Disable_Product_' in line or 'SSO_Connection_' in line) and '=' in line:
            continue

        if '=' in line and not line.strip().startswith('#'):
            key = line.split('=')[0].strip()
            if key == 'destination_repo_github_url':
                updated_lines.append(f"{key}={data['destRepo']}\n")
            elif key == 'pr_title':
                updated_lines.append(f"{key}={data['prTitle']}\n")
            elif key == 'commit_message':
                updated_lines.append(f"{key}={data['commitMessage']}\n")
            elif key == 'branchName':
                updated_lines.append(f"{key}={data['branchName']}\n")
            elif key == 'workingDirectory':
                updated_lines.append(f"{key}={results_dir}\n")
            else:
                updated_lines.append(line)
        else:
            updated_lines.append(line)

    # Check if commit_message key exists, if not add it before workingDirectory
    has_commit_message = any(
        l.strip().startswith('commit_message=') for l in updated_lines if not l.strip().startswith('#')
    )
    if not has_commit_message:
        # Insert after pr_title
        for i, l in enumerate(updated_lines):
            if l.strip().startswith('pr_title='):
                updated_lines.insert(i + 1, f"commit_message={data['commitMessage']}\n")
                break

    # Insert SSO connections after "# List of Products to be created"
    if products_line_index != -1:
        conn_lines = []
        for idx, conn in enumerate(data['connections'], 1):
            conn_lines.append(
                f"SSO_Connection_{idx}={conn['displayName']}, {conn['connectionName']}, {conn['ssoUrl']}\n"
            )

        updated_lines = (
            updated_lines[:products_line_index + 1] +
            conn_lines +
            ['\n'] +
            updated_lines[products_line_index + 1:]
        )

    with open(PARAMS_FILE, 'w') as f:
        f.writelines(updated_lines)

    return jsonify({'success': True, 'workdir': results_dir})

@app.route('/api/sso-connection/run', methods=['POST'])
def sso_connection_run():
    script = SCRIPTS_DIR / 'PCM_Add_SSO_Connection.py'
    if not script.exists():
        return jsonify({'error': 'SSO connection script not found'}), 404

    try:
        result = subprocess.run(
            ['python3', str(script)],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
            timeout=300
        )
        return jsonify({
            'stdout': result.stdout,
            'stderr': result.stderr,
            'returncode': result.returncode
        })
    except subprocess.TimeoutExpired:
        return jsonify({'error': 'Script execution timed out'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/scan-all-tenants')
def scan_all_tenants():
    return render_template('scan_all_tenants.html')

@app.route('/view-products-by-tenant')
def view_products_by_tenant():
    return render_template('view_products_by_tenant.html')

SCAN_OUTPUT_DIR = RESULTS_DIR / 'scan'

@app.route('/api/view-products-by-tenant/fetch', methods=['POST'])
def fetch_tenant_products():
    data = request.json or {}
    tenant_id = data.get('tenantId', '').strip()
    if not tenant_id:
        return jsonify({'error': 'Tenant ID is required'}), 400

    script = SCRIPTS_DIR / 'fetch_tenant_products.py'
    if not script.exists():
        return jsonify({'error': 'fetch_tenant_products.py not found'}), 404

    try:
        result = subprocess.run(
            ['python3', str(script), tenant_id],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
            timeout=120
        )
        if result.returncode != 0:
            error_msg = result.stderr.strip() or result.stdout.strip() or 'Script failed'
            return jsonify({'error': error_msg}), 500

        import json as json_mod
        products = json_mod.loads(result.stdout)
        return jsonify({'products': products})
    except subprocess.TimeoutExpired:
        return jsonify({'error': 'Timed out cloning/scanning the repository'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/scan-tenants/run', methods=['POST'])
def scan_tenants_run():
    data = request.json or {}
    limit = str(data.get('limit', 1000))
    cleanup = str(data.get('cleanup', True)).lower()

    script = SCRIPTS_DIR / 'tenant_product_analyzer.py'
    if not script.exists():
        return jsonify({'error': 'tenant_product_analyzer.py not found'}), 404

    SCAN_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    try:
        result = subprocess.run(
            ['python3', str(script), limit, cleanup, str(SCAN_OUTPUT_DIR)],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
            timeout=600
        )
        return jsonify({
            'stdout': result.stdout,
            'stderr': result.stderr,
            'returncode': result.returncode
        })
    except subprocess.TimeoutExpired:
        return jsonify({'error': 'Script execution timed out (10 min limit)'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/scan-tenants/results/<report_type>', methods=['GET'])
def scan_tenants_results(report_type):
    file_map = {
        'definitions': SCAN_OUTPUT_DIR / 'product_definitions.json',
        'count': SCAN_OUTPUT_DIR / 'products_count_by_tenant.txt',
        'types': SCAN_OUTPUT_DIR / 'product_type_count_by_tenant.txt'
    }

    filepath = file_map.get(report_type)
    if not filepath:
        return jsonify({'error': 'Invalid report type'}), 400

    if not filepath.exists():
        return jsonify({'error': f'Report not found. Run the scan first.'}), 404

    try:
        content = filepath.read_text(encoding='utf-8')
        return jsonify({'content': content, 'filename': filepath.name})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/readme', methods=['GET'])
def get_readme():
    readme_file = BASE_DIR / 'README.md'
    if not readme_file.exists():
        return jsonify({'error': 'README.md not found'}), 404
    
    try:
        content = readme_file.read_text(encoding='utf-8')
        return jsonify({'content': content})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("🚀 Starting PCM Tenants Configuration Toolkit Web UI")
    print("📍 Open http://localhost:5000 in your browser")
    app.run(debug=True, host='0.0.0.0', port=5000)
