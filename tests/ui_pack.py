from pathlib import Path
import sys,shutil,zipfile,json,os
from ui_evidence import identity, filename, describe
app,version,source=sys.argv[1:4]
mode, = sys.argv[4:] or ['probe']
build=identity(app,version,mode)
dest=Path("ui-package")
dest.mkdir(exist_ok=True)
zipname=dest/filename(build)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from portable_layout import install, verify
if source=='portable':
    base=Path('portable')/app
    for name in ['BUILD_INFO.json','build-info.json']:
        p=base/name
        if p.is_file():
            obj=json.loads(p.read_text(encoding='utf-8-sig'))
            obj.update(version=version,source_commit=os.environ['GITHUB_SHA'],test_build=True)
            p.write_text(json.dumps(obj,indent=2),encoding='utf-8')
    # The rebuilt EXE reads external JSON from the portable runtime.
    resources = Path("src") / app.lower() / "locales"
    target = base / "_internal" / app.lower() / "locales"
    for language in ("de", "en"):
        name = language + ".json"
        data = (resources / name).read_bytes()
        json.loads(data)
        target.mkdir(parents=True, exist_ok=True)
        (target / name).write_bytes(data)
    from package_guard import copy_sources
    copy_sources(base / 'source')
    from package_guard import POLICY
    import hashlib
    # The existing 1.0 runtime ZIPs are pinned. A new manifest needs an explicit review.
    if hashlib.sha256((base / 'runtime_manifest.json').read_bytes()).hexdigest() != POLICY['runtime_manifest_sha256']:
        raise ValueError('Unexpected runtime manifest')
    install(base)
    with zipfile.ZipFile(zipname,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        for file in base.rglob('*'):
            if file.is_file():z.write(file,file.relative_to(base.parent))
    with zipfile.ZipFile(zipname) as archive:
        for name in ("de.json", "en.json"):
            entry = (target / name).relative_to(base.parent).as_posix()
            if archive.read(entry) != (resources / name).read_bytes():
                raise RuntimeError(f"Stale language file: {entry}")
    shutil.rmtree(base)
else:
    original,=Path().glob(source)
    shutil.copyfile(original,zipname)
verify(zipname)
manifest=describe(zipname,build)
(dest/'build.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
sha=manifest['archive_sha256']
print('BUILD_IDENTITY',json.dumps(manifest))
print('PACKAGE',zipname,zipname.stat().st_size,sha)
(dest/'SHA256SUMS.txt').write_text(f'{sha}  {zipname.name}\n',encoding='ascii')
