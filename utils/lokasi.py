"""File path: folder path + nama file + ekstensi (materi 'File Paths')."""
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER_DATA = os.path.join(BASE_DIR, "data")
FOLDER_OUTPUT = os.path.join(BASE_DIR, "output")


def path_data(nama_file):
    return os.path.join(FOLDER_DATA, nama_file)


def path_output(nama_file):
    os.makedirs(FOLDER_OUTPUT, exist_ok=True)
    return os.path.join(FOLDER_OUTPUT, nama_file)
