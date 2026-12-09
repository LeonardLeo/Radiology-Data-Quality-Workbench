from io import BytesIO
from zipfile import ZipFile
from PIL import Image
from radiology_qc.nlm_probe import inspect_archive

def test_archive_probe_is_bounded_and_mask_aware():
    image=BytesIO()
    Image.new("L",(128,128),100).save(image,format="PNG")
    archive=BytesIO()
    with ZipFile(archive,"w") as z:
        z.writestr("../../escape.png",image.getvalue())
        z.writestr("masks/test.png",image.getvalue())
        z.writestr("images/invalid.png",b"bad")
    archive.seek(0)
    result=inspect_archive(archive,len(archive.getvalue()),"test")
    assert result["archive_entries"]==3
    assert result["image_candidates"]==2
    assert result["decoded"]==1
    assert result["unsupported"]==1
    assert result["excluded_mask_files"]==1
