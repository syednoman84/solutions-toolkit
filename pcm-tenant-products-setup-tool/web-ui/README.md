# 🌐 PCM Tenants Configuration Toolkit - Web UI

A Flask-based web interface for managing PCM tenant configurations.

## 🚀 Quick Start

### 1️⃣ Install Dependencies

```bash
cd web-ui
pip install -r requirements.txt
```

### 2️⃣ Start the Server

```bash
python app.py
```

Or use the startup script:

```bash
./start.sh
```

### 3️⃣ Open in Browser

Navigate to: **http://localhost:5000**

## ✨ Features

- 🎨 **Modern UI** - Beautiful gradient design with smooth animations
- 📝 **Form-based Configuration** - Easy-to-use forms for all settings
- ➕ **Dynamic Product Management** - Add/remove products on the fly
- ✅ **Form Validation** - Ensures all required fields are filled before execution
- 💾 **Auto-save params.txt** - Automatically updates the params.txt file
- 🚀 **One-click Execution** - Run setup scripts directly from the browser
- ✅ **Integrated Validation** - Run validation scripts and see results instantly
- 📊 **Product Summary** - View all created products in real-time
- 🔔 **Completion Alerts** - Popup notifications when processes complete
- 📱 **Responsive Design** - Works on desktop and mobile
- 🗂️ **Isolated Workdir** - All files stored in web-ui/workdir

## 📂 Structure

```
web-ui/
├── app.py                 # Flask backend server
├── requirements.txt       # Python dependencies
├── start.sh              # Startup script
├── .gitignore            # Git ignore rules
├── workdir/              # Working directory (auto-created)
│   ├── destination/      # Cloned tenant repo
│   ├── static-repo/      # Cloned static files
│   └── template_vars/    # Cloned template vars
├── templates/
│   └── index.html        # Main UI template
├── README.md             # This file
└── WORKDIR-INFO.md       # Working directory documentation
```

## 🔧 How It Works

### Backend (app.py)

The Flask server provides REST API endpoints:

- `GET /` - Serves the main UI
- `GET /api/load-params` - Loads existing params.txt
- `POST /api/save-params` - Saves configuration to params.txt (automatically sets workingDirectory to web-ui/workdir)
- `POST /api/run-setup` - Executes PCM_Tenants_Configs_Setup.py
- `POST /api/validate/<type>` - Runs validation scripts

**Important:** When running from the web UI, the `workingDirectory` is automatically set to `web-ui/workdir`. This keeps all cloned repositories and generated files isolated within the web-ui folder.

### Frontend (index.html)

Single-page application with 4 tabs:

1. **🚀 Setup** - Configure tenant and products
2. **✅ Validate** - Run validation scripts
3. **📊 Summary** - View product summary
4. **ℹ️ About** - Documentation

## 🎯 Usage

### Configure and Run Setup

1. Fill in the form fields:
   - **Destination Repository URL** (required)
   - **Tenant Domain** (required)
   - **Tenant ID** (required)
   - **Platform Tag for Default Template Vars** (required)
   - **Pull Request Title** (required)
   - **Branch Name** (required)
2. Add/remove products as needed (at least one required)
3. Click "🚀 Run Setup" to execute
4. View real-time output in the console area
5. Get a popup notification when complete

### Validate Configuration

1. Go to the "✅ Validate" tab
2. Click validation buttons to run checks:
   - **📊 Validate Template Vars** - Verifies template_vars were copied correctly
   - **📄 Validate Env Files** - Checks environment file placeholders
   - **✅ Validate All** - Runs all validation scripts
3. View results instantly

**Note:** Validation scripts check files in the local `web-ui/workdir/destination` directory, not the remote GitHub branch.

### View Product Summary

1. Go to the "📊 Summary" tab
2. Click "Show Product Summary"
3. See all created products and their definitions from `web-ui/workdir/destination/product`

## ✅ Form Validation

The UI validates all inputs before execution:

- ✅ All text fields must be filled
- ✅ At least one product must be added
- ✅ Product names cannot be empty
- ⚠️ Validation errors show specific alert messages
- 🛑 Setup is blocked until all validations pass

## 🔔 Completion Notifications

After running setup, you'll receive a popup alert:

- ✅ **Success**: "Process completed successfully! Please check logs for details."
- ⚠️ **With Errors**: "Setup completed with errors! Please check the logs for details."
- ❌ **Failed**: "Setup failed! Please check the logs for details."

## 🗂️ Working Directory

### Location
When using the web UI, all files are stored in:
```
web-ui/workdir/
```

This path is **dynamically calculated** relative to the web-ui folder, so it works on any machine without hardcoding.

### What's Inside
```
workdir/
├── destination/          # Cloned tenant config repo
│   ├── app/
│   ├── env/
│   └── product/         # Generated products
├── static-repo/         # Cloned static files repo
└── template_vars/       # Cloned template vars repo
```

### Cleanup Behavior
- **At Start**: workdir is always deleted to ensure a clean state
- **At End**: Controlled by `cleanup_after_run` in params.txt
  - `false` (default) - Keeps workdir for inspection
  - `true` - Deletes workdir after completion

See [WORKDIR-INFO.md](WORKDIR-INFO.md) for more details.

## 🔒 Security Notes

- This UI runs locally on your machine
- All scripts execute with your user permissions
- No data is sent to external servers
- params.txt is saved in the parent directory
- workdir is excluded from version control

## 🛠️ Troubleshooting

### Port Already in Use

If port 5000 is busy, edit `app.py` and change:
```python
app.run(debug=True, host='0.0.0.0', port=5001)  # Use different port
```

### Scripts Not Found

Ensure the web-ui folder is inside the correct directory:
```
pcm-tenant-products-setup-tool/
├── scripts/
│   ├── PCM_Tenants_Configs_Setup.py
│   ├── validate_template_vars.py
│   ├── validate_env_files.py
│   └── print_products_summary.py
├── params/
│   └── params.txt
└── web-ui/
    └── app.py
```

### Permission Errors

Make sure you have write permissions for the parent directory.

### Validation Shows "Directory Not Found"

- Ensure setup script completed successfully
- Check that `web-ui/workdir/destination` exists
- Verify `cleanup_after_run=false` in params.txt

### Form Won't Submit

- Check that all required fields are filled
- Ensure at least one product is added with a name
- Look for validation alert messages

## 📌 Notes

- The server must be running to use the UI
- All changes are saved to the actual params.txt file in the parent directory
- Scripts execute in the parent directory context
- Output is displayed in real-time
- **Working directory is automatically set to `web-ui/workdir`** when running from the UI
- All cloned repositories and generated files are stored in `web-ui/workdir`
- The `web-ui/workdir` folder is excluded from version control
- Validation scripts check local files in workdir, not remote GitHub branches
- Only stderr from failed commands (non-zero exit code) is shown as errors
- Git progress messages are not displayed as errors
