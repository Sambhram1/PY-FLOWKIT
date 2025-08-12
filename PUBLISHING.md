# 📦 Publishing PyFlowKit to PyPI

## 📋 Pre-Publishing Checklist

### 1. **Prepare Your Package**

```bash
# Ensure git is set up with proper versioning
cd pyflowkit
git status
git add .
git commit -m "Final package for release"
git tag v0.1.0  # This sets the version via setuptools-scm
```

### 2. **Install Publishing Tools**

```bash
pip install build twine
```

### 3. **Create PyPI Account**
- Go to [pypi.org](https://pypi.org/account/register/)
- Create an account
- **Important**: Enable 2FA (Two-Factor Authentication)
- Generate an API token at [pypi.org/manage/account/token/](https://pypi.org/manage/account/token/)

### 4. **Test Your Package Locally**

```bash
# Build the package
python -m build

# Install locally to test
pip install dist/pyflowkit-*.whl

# Test CLI works
pyflow --help
pyflow new test-install --template rag
cd test-install
pyflow validate
```

## 🚀 Publishing Steps

### 1. **Build Distribution Files**

```bash
# Clean previous builds
rm -rf dist/ build/ *.egg-info/

# Build wheel and source distribution
python -m build
```

This creates:
- `dist/pyflowkit-0.1.0-py3-none-any.whl` (wheel)
- `dist/pyflowkit-0.1.0.tar.gz` (source distribution)

### 2. **Test on TestPyPI First**

```bash
# Upload to TestPyPI (practice)
twine upload --repository testpypi dist/*

# Test install from TestPyPI
pip install --index-url https://test.pypi.org/simple/ pyflowkit
```

### 3. **Upload to Real PyPI**

```bash
# Upload to real PyPI
twine upload dist/*
```

When prompted:
- **Username**: `__token__`
- **Password**: Your API token (starts with `pypi-`)

### 4. **Verify Installation**

```bash
# Install from PyPI
pip install pyflowkit

# Test it works
pyflow --help
```

## 🔧 Configuration Files

### `.pypirc` (Optional)
Create `~/.pypirc` for credentials:

```ini
[distutils]
index-servers =
    pypi
    testpypi

[pypi]
username = __token__
password = pypi-your-api-token-here

[testpypi]
repository = https://test.pypi.org/legacy/
username = __token__
password = pypi-your-test-api-token-here
```

## 📊 Post-Publishing

### 1. **Update Documentation**

```bash
# Update README badges with real PyPI links
# Update installation instructions
# Add changelog/release notes
```

### 2. **GitHub Release**

```bash
# Create GitHub release
git tag v0.1.0
git push origin v0.1.0

# Go to GitHub → Releases → Create release
# Add release notes and link to PyPI
```

### 3. **Monitor & Maintain**

- Set up GitHub Actions for automated publishing
- Monitor PyPI download stats
- Respond to issues and PRs
- Plan next version features

## 🤖 Automated Publishing (GitHub Actions)

Create `.github/workflows/publish.yml`:

```yaml
name: Publish to PyPI

on:
  push:
    tags:
      - 'v*'

jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4
      with:
        fetch-depth: 0  # Need full history for setuptools-scm
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.9'
    
    - name: Install dependencies
      run: |
        pip install build twine
    
    - name: Build package
      run: python -m build
    
    - name: Publish to PyPI
      env:
        TWINE_USERNAME: __token__
        TWINE_PASSWORD: ${{ secrets.PYPI_API_TOKEN }}
      run: twine upload dist/*
```

Add your PyPI API token as `PYPI_API_TOKEN` in GitHub repository secrets.

## ⚡ Quick Publish Commands

For future releases:

```bash
# 1. Update version and commit
git add .
git commit -m "Release v0.2.0"
git tag v0.2.0

# 2. Build and publish
rm -rf dist/
python -m build
twine upload dist/*

# 3. Push to GitHub
git push origin main --tags
```

## 🎯 Package Naming Tips

- **pyflowkit** is available (good choice!)
- Check availability: `pip search pyflowkit` or visit [pypi.org/project/pyflowkit](https://pypi.org/project/pyflowkit)
- Choose memorable, descriptive names
- Avoid trademarks and existing popular packages

## 🛡️ Security Best Practices

1. **Use API tokens** instead of username/password
2. **Enable 2FA** on PyPI account
3. **Limit token scope** to specific projects
4. **Store tokens securely** (GitHub Secrets, not in code)
5. **Regular token rotation**

---

**Ready to publish?** Follow the steps above and your PyFlowKit package will be available worldwide with `pip install pyflowkit`! 🚀
