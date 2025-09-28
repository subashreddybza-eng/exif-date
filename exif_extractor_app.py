#!/usr/bin/env python3
"""
Streamlit EXIF DateTime Extractor
Extract DateTime from image EXIF data using Pillow
"""

import streamlit as st
import os
import csv
from PIL import Image, ExifTags
import pandas as pd
import tempfile
from datetime import datetime

# Set page configuration
st.set_page_config(
    page_title="EXIF DateTime Extractor",
    page_icon="📸",
    layout="wide"
)

# App title and description
st.title("📸 EXIF DateTime Extractor")
st.markdown("""
Extract **DateTime information** from image EXIF data and export to CSV.
Supported formats: JPG, JPEG, PNG, TIF, TIFF
""")

def extract_datetime_pillow(filepath):
    """Extract datetime from image using Pillow"""
    try:
        with Image.open(filepath) as img:
            # Extract EXIF data
            exif_data = img._getexif()
            
            if exif_data is not None:
                # Map EXIF tags to human-readable names
                exif = {
                    ExifTags.TAGS.get(tag, tag): value
                    for tag, value in exif_data.items()
                }
                
                # Try different datetime tags
                datetime_tags = [
                    'DateTime',
                    'DateTimeOriginal',
                    'DateTimeDigitized',
                    'Date/Time',
                    'Create Date'
                ]
                
                for tag in datetime_tags:
                    if tag in exif:
                        return str(exif[tag])
            
            return "No datetime found in EXIF"
            
    except Exception as e:
        return f"Error: {str(e)}"

def extract_datetime(filepath):
    """Main datetime extraction function - tries multiple methods"""
    # First try with Pillow
    result = extract_datetime_pillow(filepath)
    
    # If Pillow fails or no datetime found, try exifread if available
    if ("No datetime found" in result or "Error" in result) and 'exifread' in globals():
        try:
            import exifread
            with open(filepath, 'rb') as f:
                tags = exifread.process_file(f, details=False, stop_tag='UNDEF')
            dt = tags.get("Image DateTime") or tags.get("EXIF DateTimeOriginal")
            if dt:
                return str(dt)
        except ImportError:
            pass  # exifread not available
        except Exception as e:
            return f"Error: {str(e)}"
    
    return result

def main():
    # Sidebar for instructions
    with st.sidebar:
        st.header("ℹ️ Instructions")
        st.markdown("""
        1. **Upload images** using the file uploader below
        2. **View the extracted datetime** data in the table
        3. **Download the CSV file** with all results
        """)
        
        st.header("📁 Quick Start")
        st.markdown("""
        - Select multiple image files
        - Click **Extract DateTime**
        - Download your CSV results
        """)

    # File uploader for multiple files
    st.subheader("📤 Upload Images")
    uploaded_files = st.file_uploader(
        "Choose image files",
        type=["jpg", "jpeg", "png", "tif", "tiff"],
        accept_multiple_files=True,
        help="Select multiple image files to extract EXIF data"
    )

    # Process uploaded files
    if uploaded_files:
        st.success(f"📁 {len(uploaded_files)} images ready for processing")
        
        # Show file list
        with st.expander("📋 View Uploaded Files"):
            for i, uploaded_file in enumerate(uploaded_files):
                st.write(f"{i+1}. {uploaded_file.name} ({uploaded_file.size / 1024:.1f} KB)")

        if st.button("🚀 Extract DateTime from Images", type="primary", use_container_width=True):
            process_uploaded_files(uploaded_files)

def process_uploaded_files(uploaded_files):
    """Process uploaded files and display results"""
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    results = []
    total_files = len(uploaded_files)
    
    # Create a temporary directory for processing
    with tempfile.TemporaryDirectory() as temp_dir:
        for i, uploaded_file in enumerate(uploaded_files):
            # Update progress
            progress = (i + 1) / total_files
            progress_bar.progress(progress)
            status_text.text(f"🔍 Processing {i+1}/{total_files}: {uploaded_file.name}")
            
            # Save uploaded file temporarily
            temp_path = os.path.join(temp_dir, uploaded_file.name)
            with open(temp_path, "wb") as f:
                f.write(uploaded_file.getvalue())
            
            # Extract datetime
            dt = extract_datetime(temp_path)
            results.append({
                "Filename": uploaded_file.name, 
                "DateTime": dt,
                "FileSize_KB": round(uploaded_file.size / 1024, 1)
            })
    
    progress_bar.empty()
    status_text.empty()
    
    # Display results
    display_results(results)

def display_results(results):
    """Display results and provide download option"""
    if not results:
        st.error("No results to display.")
        return
    
    # Convert to DataFrame for better display
    df = pd.DataFrame(results)
    
    # Display statistics
    st.subheader("📊 Extraction Summary")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Images", len(results))
    
    with col2:
        successful = len([r for r in results if "Error" not in r["DateTime"] and "No datetime" not in r["DateTime"]])
        st.metric("Successful", successful)
    
    with col3:
        failed = len([r for r in results if "Error" in r["DateTime"]])
        st.metric("Errors", failed)
    
    with col4:
        no_data = len([r for r in results if "No datetime" in r["DateTime"]])
        st.metric("No Data", no_data)
    
    # Display data table
    st.subheader("📋 Extracted Data")
    st.dataframe(df, use_container_width=True, height=400)
    
    # Provide CSV download
    st.subheader("💾 Download Results")
    
    # Convert to CSV
    csv_data = df.to_csv(index=False).encode('utf-8')
    
    # Generate filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"extracted_datetimes_{timestamp}.csv"
    
    st.download_button(
        label="📥 Download CSV File",
        data=csv_data,
        file_name=filename,
        mime="text/csv",
        type="primary",
        use_container_width=True
    )
    
    # Show files with issues
    problematic_files = [r for r in results if "Error" in r["DateTime"] or "No datetime" in r["DateTime"]]
    if problematic_files:
        st.subheader("⚠️ Files with Issues")
        issue_df = pd.DataFrame(problematic_files)
        st.dataframe(issue_df, use_container_width=True)

if __name__ == "__main__":
    main()
