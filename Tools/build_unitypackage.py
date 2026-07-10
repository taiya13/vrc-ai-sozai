#!/usr/bin/env python3
"""
Unity なしで .meta 生成 + .unitypackage を構築するビルドスクリプト(CatAssets 用)。

- GUID は「アセットの相対パスの md5」で決定的に生成(再ビルドしても不変)。
- .cs は MonoImporter、フォルダは folderAsset、その他は DefaultImporter の .meta を生成。
- .meta はリポジトリにも書き出す(Assets/ を直接コピーしても GUID が安定するように)。
"""
import hashlib
import io
import os
import tarfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_ROOT = os.path.join(REPO, "Assets")
OUT_DIR = os.path.join(REPO, "dist")
PKG_NAME = "CatAssets.unitypackage"


def guid_for(rel_path):
    return hashlib.md5(("vrc-ai-sozai/" + rel_path.replace("\\", "/")).encode("utf-8")).hexdigest()


def script_meta(guid):
    return (
        "fileFormatVersion: 2\n"
        f"guid: {guid}\n"
        "MonoImporter:\n"
        "  externalObjects: {}\n"
        "  serializedVersion: 2\n"
        "  defaultReferences: []\n"
        "  executionOrder: 0\n"
        "  icon: {instanceID: 0}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def folder_meta(guid):
    return (
        "fileFormatVersion: 2\n"
        f"guid: {guid}\n"
        "folderAsset: yes\n"
        "DefaultImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def default_meta(guid):
    return (
        "fileFormatVersion: 2\n"
        f"guid: {guid}\n"
        "TextScriptImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


folder_assets = []  # (rel_path, abs_path)
file_assets = []    # (rel_path, abs_path)

for dirpath, dirnames, filenames in os.walk(ASSETS_ROOT):
    dirnames.sort()
    filenames.sort()
    rel_dir = os.path.relpath(dirpath, REPO).replace("\\", "/")
    if rel_dir != "Assets":
        folder_assets.append((rel_dir, dirpath))
    for fn in filenames:
        if fn.endswith(".meta"):
            continue
        file_assets.append((rel_dir + "/" + fn, os.path.join(dirpath, fn)))


def meta_for(rel, is_folder):
    g = guid_for(rel)
    if is_folder:
        return g, folder_meta(g)
    if rel.endswith(".cs"):
        return g, script_meta(g)
    return g, default_meta(g)


entries = []  # (guid, meta_content, rel_path, abs_path or None)

for rel, ab in folder_assets:
    g, m = meta_for(rel, True)
    with open(ab + ".meta", "w", newline="\n") as f:
        f.write(m)
    entries.append((g, m, rel, None))

for rel, ab in file_assets:
    g, m = meta_for(rel, False)
    with open(ab + ".meta", "w", newline="\n") as f:
        f.write(m)
    entries.append((g, m, rel, ab))

os.makedirs(OUT_DIR, exist_ok=True)
pkg_path = os.path.join(OUT_DIR, PKG_NAME)


def add_bytes(tar, name, data):
    info = tarfile.TarInfo(name)
    info.size = len(data)
    info.mtime = 0  # 決定的ビルド
    tar.addfile(info, io.BytesIO(data))


with tarfile.open(pkg_path, "w:gz") as tar:
    for g, meta, rel, ab in entries:
        add_bytes(tar, f"{g}/pathname", rel.encode("utf-8"))
        add_bytes(tar, f"{g}/asset.meta", meta.encode("utf-8"))
        if ab is not None:
            with open(ab, "rb") as f:
                add_bytes(tar, f"{g}/asset", f.read())

print(f"built: {pkg_path}")
print(f"  assets: {len(file_assets)} files, {len(folder_assets)} folders")
