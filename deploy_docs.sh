#!/bin/bash

# BenchToByte GitHub Pages Deployment Script
# This script helps you push the documentation to GitHub Pages

echo "🚀 BenchToByte GitHub Pages Setup"
echo "===================================="

# Check if we're in a git repo
if [ ! -d ".git" ]; then
    echo "📦 Initialising Git repository..."
    git init
    git branch -M main
fi

# Check if docs/index.html exists
if [ ! -f "docs/index.html" ]; then
    echo "❌ Error: docs/index.html not found!"
    exit 1
fi

echo "✅ Documentation found"

# Create or update .gitignore
cat > .gitignore << 'EOF'
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# BenchToByte specific
.btb.db
daily_log.md

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
EOF

echo "✅ .gitignore updated"

# Stage files
git add .
git status

echo ""
echo "📝 Next steps:"
echo "1. Run: git commit -m 'Initial BenchToByte documentation'"
echo "2. Create a new GitHub repository at https://github.com/new"
echo "3. Run: git remote add origin https://github.com/YOUR_USERNAME/BenchToByte.git"
echo "4. Run: git push -u origin main"
echo "5. Go to repository Settings → Pages"
echo "6. Set Source to 'Deploy from a branch'"
echo "7. Select branch 'main' and folder '/docs'"
echo "8. Your site will be live at: https://YOUR_USERNAME.github.io/BenchToByte/"
echo ""
echo "📄 To generate a PDF manual:"
echo "   - Open https://YOUR_USERNAME.github.io/BenchToByte/ in your browser"
echo "   - Click the 'BenchToByte_Manual.pdf (Print to Save)' link"
echo "   - Choose 'Save as PDF' from the print dialog"
