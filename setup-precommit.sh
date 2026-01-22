#!/bin/bash

# Setup pre-commit hooks for all project folders
# Usage: ./setup-precommit.sh

set -e

echo "🔧 Setting up pre-commit hooks for FastAPI projects"
echo "=" * 50

# Function to setup pre-commit in a directory
setup_precommit() {
    local dir=$1
    echo "📁 Setting up pre-commit in: $dir"

    cd "$dir"

    # Install pre-commit if not already installed
    if ! command -v pre-commit &> /dev/null; then
        echo "  📦 Installing pre-commit..."
        pip3 install pre-commit
    fi

    # Install pre-commit hooks
    echo "  🔗 Installing pre-commit hooks..."
    pre-commit install

    # Run pre-commit on all files (optional)
    echo "  🧹 Running pre-commit on all files..."
    pre-commit run --all-files || echo "  ⚠️  Some hooks failed - this is normal for first run"

    echo "  ✅ Pre-commit setup complete for $dir"
    echo ""

    cd - > /dev/null
}

# Get the script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Setup pre-commit for each project folder
echo "🚀 Starting pre-commit setup..."
echo ""

# Root project
echo "📂 Setting up root project..."
setup_precommit "$SCRIPT_DIR"

# Project 1 - FastAPI PostgreSQL
if [ -d "$SCRIPT_DIR/1" ]; then
    setup_precommit "$SCRIPT_DIR/1"
fi

# Project 2_3 - GitHub Scrapper
if [ -d "$SCRIPT_DIR/2_3" ]; then
    setup_precommit "$SCRIPT_DIR/2_3"
fi

# Project 4 - ClickHouse Phrases Test
if [ -d "$SCRIPT_DIR/4" ]; then
    setup_precommit "$SCRIPT_DIR/4"
fi

echo "🎉 Pre-commit setup completed for all projects!"
echo ""
echo "📋 Usage:"
echo "  - Hooks will run automatically on git commit"
echo "  - Run manually: pre-commit run --all-files"
echo "  - Update hooks: pre-commit autoupdate"
echo ""
echo "🔧 Configured hooks:"
echo "  ✅ Black (code formatting)"
echo "  ✅ isort (import sorting)"
echo "  ✅ flake8 (linting)"
echo "  ✅ mypy (type checking)"
echo "  ✅ bandit (security)"
echo "  ✅ General file checks"
echo "  ✅ Dockerfile linting"
echo "  ✅ SQL formatting (project 4)"
