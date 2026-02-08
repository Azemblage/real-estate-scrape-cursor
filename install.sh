#!/bin/bash

set -e

echo "🏠 Real Estate Deal Finder - Installation Script"
echo "================================================"

# Try to find Python 3.11, 3.10, or 3.8+
PYTHON_BIN=""
for ver in 3.11 3.10 3.9 3.8; do
    if command -v python$ver >/dev/null 2>&1; then
        PYTHON_BIN="python$ver"
        break
    fi
done

if [ -z "$PYTHON_BIN" ]; then
    echo "❌ Error: Python 3.8, 3.9, 3.10, or 3.11 is required. Please install Python 3.11 (recommended) or 3.10."
    exit 1
fi

PYTHON_VERSION=$($PYTHON_BIN --version 2>&1 | awk '{print $2}')
echo "✅ Using Python: $PYTHON_BIN ($PYTHON_VERSION)"

# Create virtual environment
echo "🔄 Creating virtual environment..."
$PYTHON_BIN -m venv venv

# Activate virtual environment
echo "🔄 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "🔄 Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "🔄 Installing dependencies..."
pip install -r requirements.txt

echo "✅ Installation completed successfully!"
echo ""
echo "🚀 To start the application:"
echo "   1. Activate the virtual environment: source venv/bin/activate"
echo "   2. Run the application: python run.py"
echo "   3. Open your browser and go to: http://localhost:8000"
echo ""
echo "📚 For more information, see the README.md file." 