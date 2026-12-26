import json

import pytest

from experiments.submission_metadata import load_metadata


def test_names_are_values(tmp_path):
    path = tmp_path / "submission.json"
    member = {"Tên mẫu": "", "student_id": "", "role": "M1"}
    meta = {"group": "", "school": "", "instructor": "", "members": [member]}
    path.write_text(json.dumps(meta), encoding="utf8")
    with pytest.raises(TypeError, match=r"members\[0\]\.name"):
        load_metadata(path)
    member.pop("Tên mẫu")
    member["name"] = "Tên mẫu"
    member["student_id"] = "00123"
    path.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8-sig")
    assert load_metadata(path) == meta


def test_minimal_members(tmp_path):
    path = tmp_path / "submission.json"
    meta = {"members": [{"name": "Tên mẫu", "role": "M1"}]}
    path.write_text(json.dumps(meta), encoding="utf8")
    assert load_metadata(path) == meta


@pytest.mark.parametrize("key", ["name", "role"])
def test_blank_member_field(tmp_path, key):
    path = tmp_path / "submission.json"
    member = {"name": "Tên mẫu", "role": "M1"}
    member[key] = " "
    path.write_text(json.dumps({"members": [member]}), encoding="utf8")
    with pytest.raises(ValueError, match=key):
        load_metadata(path)
