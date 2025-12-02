# GitHub CLI Authentication

## Quick Login

### Method 1: Web Browser (Recommended)

```bash
gh auth login --web
```

This will:
1. Open your browser automatically
2. Show a code to enter
3. Complete authentication

### Method 2: Manual Browser

1. **Get login URL:**
   ```bash
   gh auth login --web
   ```

2. **Copy the URL** shown in the terminal

3. **Open in browser** and complete authentication

4. **Enter the code** shown in terminal when prompted

### Method 3: Token Authentication

1. **Generate token** at: https://github.com/settings/tokens
   - Click "Generate new token (classic)"
   - Select scopes: `repo`, `workflow`, `write:packages`
   - Copy the token

2. **Authenticate:**
   ```bash
   gh auth login --with-token < token.txt
   ```
   Or paste token when prompted

## Verify Authentication

```bash
gh auth status
```

Should show:
```
✓ Logged in to github.com as YOUR_USERNAME
```

## Push Repository

After authentication:

```bash
cd ~/medifocal\ autoclave

# Add remote (replace YOUR_USERNAME)
git remote add origin https://github.com/YOUR_USERNAME/medifocal-autoclave.git

# Or use SSH (if you have SSH keys set up)
git remote add origin git@github.com:YOUR_USERNAME/medifocal-autoclave.git

# Commit and push
git branch -M main
git commit -m "Initial commit: Raspberry Pi 4 autoclave sync system"
git push -u origin main
```

## Troubleshooting

### GitHub CLI Not Installed

**Linux (Debian/Ubuntu):**
```bash
curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg | sudo dd of=/usr/share/keyrings/githubcli-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" | sudo tee /etc/apt/sources.list.d/github-cli.list > /dev/null
sudo apt update
sudo apt install gh
```

**Other platforms:**
Visit: https://cli.github.com/manual/installation

### Authentication Issues

```bash
# Check current status
gh auth status

# Logout and re-authenticate
gh auth logout
gh auth login --web
```

### Permission Denied

Make sure you have:
- Repository creation permissions
- Push access to the repository
- Correct authentication scopes

