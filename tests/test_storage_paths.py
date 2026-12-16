from services.assets.storage_paths import extract_storage_path_from_url, filename_from_storage_path


def test_extract_storage_path_from_firebase_url():
    url = (
        "https://firebasestorage.googleapis.com/v0/b/bucket/o/"
        "tests%2Fstudy%2Fwebcam%2Fclip.webm?alt=media&token=abc"
    )
    assert extract_storage_path_from_url(url) == "tests/study/webcam/clip.webm"
    assert filename_from_storage_path("tests/study/webcam/clip.webm") == "clip.webm"


def test_extract_storage_path_invalid():
    assert extract_storage_path_from_url(None) is None
    assert extract_storage_path_from_url("https://example.com/file") is None