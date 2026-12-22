"""File JSON: json.load / json.dump (file) dan json.loads / json.dumps (string)."""
import json


def muat_json(nama_file):
    with open(nama_file, encoding="utf-8") as f:
        return json.load(f)


def simpan_json(data, nama_file):
    with open(nama_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def ke_teks(data):
    return json.dumps(data)


def dari_teks(teks):
    return json.loads(teks)
