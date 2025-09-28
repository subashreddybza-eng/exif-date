#!/usr/bin/env python3
"""
Streamlit EXIF DateTime Extractor
Extract 'Image DateTime' or fallback to 'EXIF DateTimeOriginal' from all images
in a selected folder and save into a single CSV file.
"""

import streamlit as st
import os
import csv
import exifread
from PIL import Image
import pandas as pd

# Set page configuration
st.set_page_config(
    page_title="EXIF DateTime Extractor",
    page_icon="📸",
    layout="wide"
)

# App title and description
st.title("📸 EXIF DateTime Extractor")
st.markdown("""
Extract **'Image DateTime'** or fallback to **'EXIF DateTimeOriginal'** from all images 
in a folder and export to CSV.
""")

def extract_datetime(filepath):
    """Extract datetime from image EXIF data"""
    try:
        with open(filepath, 'rb') as f:
            tags = exifread.process_file(f, details=False, stop_tag='UNDEF')
        # Try Image DateTime first, then EXIF DateTimeOriginal
        dt = tags.get("Image DateTime")
        if not dt:
            dt = tags.get("EXIF DateTimeOriginal")
        return str(dt) if dt else "No datetime found"
    except Exception as e:
        return f"Error: {str(e)}"

def main():
    # Sidebar for instructions
    with st.sidebar:
        st.header("ℹ️ Instructions")
        st.markdown("""
        1. **Select a folder** containing your images
        2. **View the extracted datetime** data in the table
        3. **Download the CSV file** with all results
        4. Supported formats: JPG, JPEG, PNG, TIF, TIFF
        """)
        
        st.header("🛠️ Features")
        st.markdown("""
        - Extracts Image DateTime
        - Falls back to EXIF DateTimeOriginal
        - Handles multiple image formats
        - Preview data before download
        - Real-time progress tracking
        """)

    # Folder selection
    st.subheader("📁 Folder Selection")
    folder_path = st.text_input(
        "Enter the path to your images folder:",
        placeholder="e.g., /path/to/your/images or C:\\Users\\YourName\\Pictures"
    )
    
    # Alternative: File uploader for multiple files
    st.subheader("📤 Or Upload Images Directly")
    uploaded_files = st.file_uploader(
        "Choose image files",
        type=["jpg", "jpeg", "png", "tif", "tiff"],
        accept_multiple_files=True,
        help="Select multiple image files to extract EXIF data"
    )

    # Process folder path
    if folder_path and os.path.exists(folder_path):
        # Find all image files in folder
        image_extensions = (".jpg", ".jpeg", ".png", ".tif", ".tiff")
        image_files = [os.path.join(folder_path, f) for f in os.listdir(folder_path)
                       if f.lower().endswith(image_extensions)]
        
        if not image_files:
            st.warning("No images found in the selected folder.")
            return
        
        st.success(f"Found {len(image_files)} images in the folder.")
        
        # Process images
        if st.button("🚀 Extract DateTime from Folder", type="primary"):
            process_images(image_files, "folder")
    
    # Process uploaded files
    elif uploaded_files:
        st.success(f"Uploaded {len(uploaded_files)} images.")
        
        if st.button("🚀 Extract DateTime from Uploads", type="primary"):
            process_uploaded_files(uploaded_files)

def process_images(image_files, source_type):
    """Process images and display results"""
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    results = []
    total_files = len(image_files)
    
    for i, filepath in enumerate(image_files):
        # Update progress
        progress = (i + 1) / total_files
        progress_bar.progress(progress)
        status_text.text(f"Processing {i+1}/{total_files}: {os.path.basename(filepath)}")
        
        # Extract datetime
        if source_type == "folder":
            dt = extract_datetime(filepath)
            filename = os.path.basename(filepath)
        else:
            # For uploaded files, save temporarily and process
            with open(filepath, "wb") as f:
                f.write(filepath.getbuffer())
            dt = extract_datetime(filepath)
            filename = filepath.name
            # Clean up temporary file
            os.remove(filepath)
        
        results.append({"File": filename, "DateTime": dt})
    
    progress_bar.empty()
    status_text.empty()
    
    # Display results
    display_results(results)

def process_uploaded_files(uploaded_files):
    """Process uploaded files"""
    import tempfile
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    results = []
    total_files = len(uploaded_files)
    
    for i, uploaded_file in enumerate(uploaded_files):
        # Update progress
        progress = (i + 1) / total_files
        progress_bar.progress(progress)
        status_text.text(f"Processing {i+1}/{total_files}: {uploaded_file.name}")
        
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded_file.name)[1]) as tmp_file:
            tmp_file.write(uploaded_file.getvalue())
            tmp_path = tmp_file.name
        
        # Extract datetime
        dt = extract_datetime(tmp_path)
        results.append({"File": uploaded_file.name, "DateTime": dt})
        
        # Clean up
        os.unlink(tmp_path)
    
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
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Images", len(results))
    with col2:
        successful = len([r for r in results if "Error" not in r["DateTime"] and "No datetime" not in r["DateTime"]])
        st.metric("Successful Extractions", successful)
    with col3:
        failed = len(results) - successful
        st.metric("Failed/No Data", failed)
    
    # Display data table
    st.subheader("📊 Extracted DateTime Data")
    st.dataframe(df, use_container_width=True)
    
    # Provide CSV download
    st.subheader("💾 Download Results")
    
    # Convert to CSV
    csv_data = df.to_csv(index=False).encode('utf-8')
    
    st.download_button(
        label="📥 Download CSV",
        data=csv_data,
        file_name="extracted_datetimes.csv",
        mime="text/csv",
        type="primary"
    )
    
    # Show sample of the data
    with st.expander("🔍 Preview CSV Format"):
        st.code(df.head().to_csv(index=False), language="csv")
    
    # Show files with issues
    problematic_files = [r for r in results if "Error" in r["DateTime"] or "No datetime" in r["DateTime"]]
    if problematic_files:
        st.subheader("⚠️ Files with Issues")
        issue_df = pd.DataFrame(problematic_files)
        st.dataframe(issue_df, use_container_width=True)

# Additional utility functions
def validate_image_file(file_path):
    """Validate if file is a valid image"""
    try:
        with Image.open(file_path) as img:
            img.verify()
        return True
    except Exception:
        return False

if __name__ == "__main__":
    main()