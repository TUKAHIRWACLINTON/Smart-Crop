#!/bin/bash
# push-to-github.sh - Automated GitHub push script

set -e

REPO_URL="https://github.com/TUKAHIRWACLINTON/Smart-Crop.git"
BRANCH="main"

echo "=========================================="
echo "Smart-Crop GitHub Push Script"
echo "=========================================="

# Check if git is initialized
if [ ! -d ".git" ]; then
    echo "❌ Git repository not initialized"
    exit 1
fi

# Check if remote is configured
if ! git remote | grep -q "origin"; then
    echo "⚠️  Remote not configured, adding..."
    git remote add origin $REPO_URL
fi

# Check for uncommitted changes
if [ -n "$(git status -s)" ]; then
    echo "⚠️  Uncommitted changes found. Staging all changes..."
    git add .
    read -p "Enter commit message: " commit_msg
    git commit -m "$commit_msg"
fi

# Display current status
echo ""
echo "📊 Current Status:"
git log -1 --oneline
echo ""

# Prompt for authentication method
echo "🔐 Authentication Method:"
echo "1) Personal Access Token (HTTPS)"
echo "2) SSH Key"
echo "3) GitHub CLI"
read -p "Choose authentication method (1-3): " auth_method

case $auth_method in
    1)
        echo "📖 Go to: https://github.com/settings/tokens/new"
        read -sp "Paste your Personal Access Token: " token
        echo ""
        git push -u origin $BRANCH 2>&1 | grep -v "^warning:"
        ;;
    2)
        echo "Switching to SSH..."
        git remote set-url origin git@github.com:TUKAHIRWACLINTON/Smart-Crop.git
        git push -u origin $BRANCH
        ;;
    3)
        echo "Using GitHub CLI..."
        git push -u origin $BRANCH
        ;;
    *)
        echo "❌ Invalid choice"
        exit 1
        ;;
esac

echo ""
echo "✅ Push Complete!"
echo "📍 Repository: $REPO_URL"
echo "🌳 Branch: $BRANCH"
echo "✨ View online: https://github.com/TUKAHIRWACLINTON/Smart-Crop"
