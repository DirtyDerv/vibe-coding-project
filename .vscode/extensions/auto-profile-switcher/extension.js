const vscode = require('vscode');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

let lastWorkspace = null;
let statusBarItem = null;

function activate(context) {
    console.log('Auto Profile Switcher extension is now active!');
    
    // Create status bar item
    statusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Right, 100);
    statusBarItem.text = "$(gear) Auto Profile";
    statusBarItem.tooltip = "Auto Profile Switcher - Click for status";
    statusBarItem.command = 'autoProfileSwitcher.showStatus';
    statusBarItem.show();
    context.subscriptions.push(statusBarItem);
    
    // Register commands
    const detectCommand = vscode.commands.registerCommand('autoProfileSwitcher.detectAndSwitch', detectAndSwitchProfile);
    const statusCommand = vscode.commands.registerCommand('autoProfileSwitcher.showStatus', showStatus);
    
    context.subscriptions.push(detectCommand);
    context.subscriptions.push(statusCommand);
    
    // Set up workspace change listeners
    setupWorkspaceListeners(context);
    
    // Run initial detection if workspace is open
    if (vscode.workspace.workspaceFolders && vscode.workspace.workspaceFolders.length > 0) {
        setTimeout(() => detectAndSwitchProfile(), 2000); // Delay to let VS Code fully load
    }
}

function setupWorkspaceListeners(context) {
    // Listen for workspace folder changes
    const workspaceChangeDisposable = vscode.workspace.onDidChangeWorkspaceFolders((event) => {
        if (event.added.length > 0) {
            console.log('Workspace folder added, detecting profile...');
            detectAndSwitchProfile();
        }
    });
    
    // Listen for configuration changes
    const configChangeDisposable = vscode.workspace.onDidChangeConfiguration((event) => {
        if (event.affectsConfiguration('autoProfileSwitcher')) {
            console.log('Auto Profile Switcher configuration changed');
        }
    });
    
    context.subscriptions.push(workspaceChangeDisposable);
    context.subscriptions.push(configChangeDisposable);
}

async function detectAndSwitchProfile() {
    const config = vscode.workspace.getConfiguration('autoProfileSwitcher');
    
    if (!config.get('enabled', true)) {
        console.log('Auto Profile Switcher is disabled');
        return;
    }
    
    const workspaceFolders = vscode.workspace.workspaceFolders;
    if (!workspaceFolders || workspaceFolders.length === 0) {
        console.log('No workspace folders open');
        return;
    }
    
    const currentWorkspace = workspaceFolders[0].uri.fsPath;
    
    // Skip if same workspace
    if (currentWorkspace === lastWorkspace) {
        return;
    }
    
    lastWorkspace = currentWorkspace;
    console.log(`Detecting profile for workspace: ${currentWorkspace}`);
    
    // Update status bar
    statusBarItem.text = "$(sync~spin) Detecting...";
    
    try {
        const workspaceRoot = config.get('workspaceRoot', 'C:/Users/woody/OneDrive/Documents/AI/Vibe Coding');
        const pythonExe = path.join(workspaceRoot, '.venv', 'Scripts', 'python.exe');
        const switcherScript = path.join(workspaceRoot, 'scripts', 'global_profile_switcher.py');
        
        // Check if files exist
        if (!fs.existsSync(pythonExe) || !fs.existsSync(switcherScript)) {
            throw new Error('Profile switcher files not found');
        }
        
        // Run detection
        const detection = await runPythonCommand(pythonExe, [switcherScript, '--detect', currentWorkspace]);
        console.log(`Detection result: ${detection}`);
        
        // Parse result: "Detected: profile-name (confidence: 0.xx)"
        const match = detection.match(/Detected: (\w+(?:-\w+)*) \(confidence: ([\d.]+)\)/);
        if (!match) {
            throw new Error('Could not parse detection result');
        }
        
        const [, profileName, confidenceStr] = match;
        const confidence = parseFloat(confidenceStr);
        const threshold = config.get('confidenceThreshold', 0.3);
        
        if (confidence >= threshold) {
            console.log(`Applying profile: ${profileName} (confidence: ${confidence})`);
            
            // Apply profile
            await runPythonCommand(pythonExe, [switcherScript, '--apply', profileName]);
            
            // Update status bar
            statusBarItem.text = `$(check) ${profileName}`;
            statusBarItem.tooltip = `Auto Profile: ${profileName} (${Math.round(confidence * 100)}% confidence)`;
            
            // Show notification
            vscode.window.showInformationMessage(
                `Applied ${profileName} profile (${Math.round(confidence * 100)}% confidence)`,
                'Show Details'
            ).then(selection => {
                if (selection === 'Show Details') {
                    showStatus();
                }
            });
            
        } else {
            console.log(`Confidence too low: ${confidence} < ${threshold}`);
            statusBarItem.text = "$(question) Unknown";
            statusBarItem.tooltip = `Auto Profile: Unknown project type (${Math.round(confidence * 100)}% confidence)`;
        }
        
    } catch (error) {
        console.error('Error in profile detection:', error);
        statusBarItem.text = "$(error) Error";
        statusBarItem.tooltip = `Auto Profile: Error - ${error.message}`;
        
        vscode.window.showErrorMessage(`Profile switcher error: ${error.message}`);
    }
}

function runPythonCommand(pythonExe, args) {
    return new Promise((resolve, reject) => {
        const process = spawn(pythonExe, args, {
            cwd: path.dirname(pythonExe)
        });
        
        let stdout = '';
        let stderr = '';
        
        process.stdout.on('data', (data) => {
            stdout += data.toString();
        });
        
        process.stderr.on('data', (data) => {
            stderr += data.toString();
        });
        
        process.on('close', (code) => {
            if (code === 0) {
                resolve(stdout.trim());
            } else {
                reject(new Error(`Process exited with code ${code}: ${stderr}`));
            }
        });
        
        process.on('error', (error) => {
            reject(error);
        });
        
        // Timeout after 30 seconds
        setTimeout(() => {
            process.kill();
            reject(new Error('Process timeout'));
        }, 30000);
    });
}

async function showStatus() {
    const config = vscode.workspace.getConfiguration('autoProfileSwitcher');
    const workspaceFolders = vscode.workspace.workspaceFolders;
    
    const statusInfo = [
        `**Auto Profile Switcher Status**`,
        ``,
        `**Enabled:** ${config.get('enabled', true) ? 'Yes' : 'No'}`,
        `**Confidence Threshold:** ${config.get('confidenceThreshold', 0.3)}`,
        `**Current Workspace:** ${workspaceFolders ? workspaceFolders[0].uri.fsPath : 'None'}`,
        `**Last Detection:** ${lastWorkspace || 'None'}`,
        ``,
        `Click "Detect Now" to manually trigger profile detection.`
    ].join('\\n');
    
    const action = await vscode.window.showInformationMessage(
        statusInfo,
        { modal: false },
        'Detect Now',
        'Settings',
        'View Logs'
    );
    
    switch (action) {
        case 'Detect Now':
            detectAndSwitchProfile();
            break;
        case 'Settings':
            vscode.commands.executeCommand('workbench.action.openSettings', '@ext:auto-profile-switcher');
            break;
        case 'View Logs':
            vscode.commands.executeCommand('workbench.action.showLogs');
            break;
    }
}

function deactivate() {
    if (statusBarItem) {
        statusBarItem.dispose();
    }
}

module.exports = {
    activate,
    deactivate
};