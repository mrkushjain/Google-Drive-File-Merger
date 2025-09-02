# This script downloads a file from a list of public Google Drive links.
# It requires the 'requests' library. If you don't have it, install it using:
# pip install requests

import requests
import re
import os

def download_google_drive_file(file_id, destination):
    """
    Downloads a file from a public Google Drive link using its file ID.
    
    Args:
        file_id (str): The ID of the Google Drive file.
        destination (str): The local path to save the downloaded file.
    
    Returns:
        bool: True if the download was successful, False otherwise.
    """
    # Google Drive direct download URL format
    download_url = f"https://drive.google.com/uc?export=download&id={file_id}"
    
    print(f"Attempting to download file with ID: {file_id}")
    
    try:
        # Send a GET request to the download URL with streaming enabled.
        response = requests.get(download_url, stream=True)
        response.raise_for_status() # Raise an exception for bad status codes (4xx or 5xx)
        
        # Check for Google Drive's "Virus scan warning" page.
        if "Content-Disposition" not in response.headers and "confirm" in response.url:
            print("Large file detected. Google Drive is redirecting through a virus scan warning.")
            new_url = response.url
            response = requests.get(new_url, stream=True)
            response.raise_for_status()

        # Get the filename from the response headers if no destination is provided.
        if os.path.basename(destination) == "default_filename":
            if "Content-Disposition" in response.headers:
                filename = re.findall("filename=\"(.+)\"", response.headers["Content-Disposition"])[0]
                destination = os.path.join(os.path.dirname(destination), filename)
            else:
                destination = os.path.join(os.path.dirname(destination), f"downloaded_file_{file_id}.unknown")

        # Open the local file in binary write mode and save the content.
        with open(destination, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        
        print(f"File downloaded successfully to: {destination}")
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"Download failed for file ID {file_id}: {e}")
        return False
    except Exception as e:
        print(f"An unexpected error occurred for file ID {file_id}: {e}")
        return False

if __name__ == "__main__":
    # Define the input file and output directory names.
    links_file = "links.txt"
    output_folder = "output"
    error_log_file = "error.txt"

    # Create the output directory if it doesn't exist.
    os.makedirs(output_folder, exist_ok=True)
    
    failed_links = []
    
    try:
        with open(links_file, 'r') as f:
            file_content = f.read()
    except FileNotFoundError:
        print(f"Error: The file '{links_file}' was not found.")
        exit()
        
    # Split the links by commas, newlines, or spaces.
    links = [link.strip() for link in re.split(r'[\s,]+', file_content) if link.strip()]

    if not links:
        print("No links found in the links.txt file.")
        exit()

    for drive_link in links:
        # Use a regular expression to find the file ID in the link.
        match = re.search(r"file/d/([a-zA-Z0-9_-]+)/", drive_link) or re.search(r"id=([a-zA-Z0-9_-]+)", drive_link)
        
        if not match:
            print(f"Skipping invalid link format: {drive_link}")
            failed_links.append(drive_link)
            continue
        
        file_id = match.group(1)
        
        # Define a temporary destination filename within the output folder.
        # The download function will try to rename it based on the file headers.
        destination_path = os.path.join(output_folder, "default_filename")
        
        if not download_google_drive_file(file_id, destination_path):
            failed_links.append(drive_link)
            
    # After the loop, create the error log file if there were failed downloads.
    if failed_links:
        print(f"\nSome files failed to download. Check '{error_log_file}' for details.")
        with open(error_log_file, 'w') as f:
            for link in failed_links:
                f.write(link + '\n')
    else:
        print("\nAll files were downloaded successfully.")
