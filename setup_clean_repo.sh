#!/bin/bash

# Script to create a clean repository with only the Storage Facility Underwriting Agent code

echo "Setting up clean repository for Storage Facility Underwriting Agent..."

# Create a temporary directory for the clean repo
TEMP_DIR="/tmp/storage-facility-uw-clean"
rm -rf $TEMP_DIR
mkdir -p $TEMP_DIR

# Copy only the Storage Facility Underwriting Agent files
cp -r . $TEMP_DIR/

# Navigate to the temp directory
cd $TEMP_DIR

# Initialize a new git repository
git init

# Add all files
git add .

# Create initial commit
git commit -m "Initial commit: Storage Facility Underwriting Agent

Complete AI-powered underwriting system for storage facility investments.

Features:
- Automated tax assessor data scraping
- Competitor rate analysis
- P&L classification and processing
- Excel model generation with formula preservation
- Interactive KPI dashboard
- Docker deployment ready"

# Add the remote repository
git remote add origin https://github.com/maddoxeriksen-12/Commercial_Storage_FacilityUW_Agent.git

# Create and switch to main branch
git branch -M main

echo "Clean repository created at: $TEMP_DIR"
echo ""
echo "To push to GitHub, run:"
echo "cd $TEMP_DIR"
echo "git push -u origin main --force"
echo ""
echo "WARNING: This will overwrite the remote repository!"
echo "Make sure you want to do this before proceeding."