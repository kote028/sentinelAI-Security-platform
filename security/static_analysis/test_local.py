import zipfile
import pytest
from security.static_analysis.local import analyze


def test_archive(tmp_path):
    path = tmp_path / "sample.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("app/main.cpp", "int main(){return 0;}")
    assert analyze(path)[0]["file"] == "app/main.cpp"
    for name, raw in [("../main.c", "int x;"), ("test.c", "a" * 65537)]:
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr(name, raw)
        with pytest.raises(ValueError):
            analyze(path)
