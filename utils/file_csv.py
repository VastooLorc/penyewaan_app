"""File CSV dengan pandas (read_csv dan DataFrame.to_csv)."""
import pandas as pd


def baca_csv(nama_file):
    return pd.read_csv(nama_file)


def simpan_csv(data, nama_file):
    """data bisa List of Dictionaries atau Dictionary of Lists."""
    pd.DataFrame(data).to_csv(nama_file, index=False)
