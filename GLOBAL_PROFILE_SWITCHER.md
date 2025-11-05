# 🎯 Global Profile Switcher Setup

## ✅ YES! Your profile switcher will work across ANY project

The automatic profile switcher is now set up to work **globally across all VS Code workspaces**, not just this one. Here's how it works:

## 🔄 How It Works

### 1. **Global Monitoring**
- Monitors VS Code processes to detect workspace changes
- Automatically analyzes any folder/project you open
- Applies the best matching profile globally to VS Code

### 2. **Intelligent Detection**
Detects project types based on:
- **Package files**: `package.json`, `requirements.txt`, `Cargo.toml`, `go.mod`
- **Framework files**: `next.config.js`, `dockerfile`, `pubspec.yaml`
- **Directory structure**: `src/`, `node_modules/`, `.git/`, `android/`
- **File extensions**: `.py`, `.js`, `.rs`, `.go`, `.dart`, `.cpp`

### 3. **Automatic Profile Application**
When you open a new project, it:
1. Scans the project structure
2. Calculates confidence scores for each profile
3. Applies the best matching profile (if confidence > 30%)
4. Installs relevant extensions
5. Updates VS Code settings globally

## 🚀 Available Profiles

Based on your current setup, these profiles are detected:

| Project Type | Triggers | Profile Applied |
|-------------|----------|----------------|
| **Web Development** | `package.json`, `webpack.config.js`, `.jsx/.tsx` files | `web-dev` |
| **Python Projects** | `requirements.txt`, `.py` files, `venv/` folder | `python-dev` |
| **Data Science** | `.ipynb` files, `conda.yaml`, `data/` folder | `data-science` |
| **DevOps** | `Dockerfile`, `docker-compose.yml`, `.yml` configs | `devops` |
| **Mobile Development** | `pubspec.yaml`, `android/`, `ios/` folders | `mobile-dev` |
| **Rust Projects** | `Cargo.toml`, `.rs` files | `rust-dev` |
| **Go Projects** | `go.mod`, `.go` files | `go-dev` |
| **C/C++ Projects** | `CMakeLists.txt`, `.cpp/.h` files | `cpp-dev` |

## 🎮 How to Use

### **Option 1: Background Service (Recommended)**
```powershell
# Start monitoring in background
.\start_profile_switcher.ps1 -Background

# Check status
.\start_profile_switcher.ps1 -Action status

# Stop when needed
.\start_profile_switcher.ps1 -Action stop
```

### **Option 2: VS Code Tasks**
- **Ctrl+Shift+P** → "Tasks: Run Task"
- Select **"Start Global Profile Switcher"**
- Runs automatically in background

### **Option 3: Manual Testing**
```powershell
# Test detection on any project
.\start_profile_switcher.ps1 -Action test

# Apply specific profile manually
python scripts/global_profile_switcher.py --apply web-dev
```

## 🧠 Smart Features

### **Learning System**
- Tracks profile switches in your RAG database
- Learns from your preferences over time
- Builds knowledge about your workflow patterns

### **Confidence-Based Switching**
- Only switches if confidence > 30%
- Prevents unnecessary profile changes
- Logs all decisions for review

### **Cross-Project Persistence**
- Settings applied globally to VS Code
- Extensions installed once, available everywhere
- Maintains consistency across all workspaces

## 📋 Quick Start

1. **Start the background service:**
   ```powershell
   .\start_profile_switcher.ps1 -Background
   ```

2. **Open any project in VS Code:**
   - VS Code will detect the project type
   - Automatically apply the best profile
   - Install relevant extensions
   - Configure optimal settings

3. **Check the magic working:**
   - Open a React project → Gets `web-dev` profile
   - Open a Python project → Gets `python-dev` profile  
   - Open a Rust project → Gets `rust-dev` profile
   - And so on...

## 🔍 Monitoring & Logs

### **View Live Activity**
```powershell
# Check current status
.\start_profile_switcher.ps1 -Action status

# View logs
Get-Content $env:USERPROFILE\.vscode\profile_switcher.log -Tail 20
```

### **Example Log Output**
```
[2025-11-05 15:10:29] [INFO] Detected workspace change: C:\Projects\MyReactApp
[2025-11-05 15:10:29] [INFO] Auto-switching to profile: web-dev (confidence: 0.85)
[2025-11-05 15:10:30] [INFO] Installed extension: bradlc.vscode-tailwindcss
[2025-11-05 15:10:31] [INFO] Applied global settings
[2025-11-05 15:10:31] [INFO] Successfully applied global profile: web-dev
```

## 🎯 Test It Now!

1. **Start the background service:**
   ```powershell
   .\start_profile_switcher.ps1 -Background
   ```

2. **Open different types of projects in VS Code:**
   - Try opening a folder with a `package.json`
   - Try opening a Python project with `.py` files
   - Try opening any other type of project

3. **Watch the magic happen:**
   - VS Code will automatically configure itself
   - Extensions will be installed as needed
   - Settings will be optimized for each project type

## 🔧 Customization

### **Add New Profiles**
Create new `.json` files in the `profiles/` directory following the existing patterns.

### **Adjust Detection Logic**
Edit `scripts/global_profile_switcher.py` to modify detection patterns or add new project types.

### **Change Confidence Threshold**
Modify the confidence threshold (currently 30%) in the switcher script.

---

**🎉 Your VS Code will now intelligently adapt to any project you open, anywhere on your system!**