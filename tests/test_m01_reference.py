from pathlib import Path
import numpy as np
import pytest

from experiments.m01 import reference as v
from modules.m01_core import advanced_metrics as q
from experiments.m01.baseline import degrade, LEVELS, dump, table
from modules import m01_quality as old


@pytest.mark.parametrize("kind",LEVELS)
def test_reproducible(kind):
    rgb = np.random.default_rng(11).integers(0,256,(32,32,3),np.uint8)
    before = rgb.copy()
    for level in (1,2,3):
        a = degrade(rgb,kind,level,"id")
        np.testing.assert_array_equal(a,degrade(rgb,kind,level,"id"))
        assert a.dtype==np.uint8 and a.shape==rgb.shape
    np.testing.assert_array_equal(rgb,before)


def test_blur_noise_contrast():
    rgb = np.random.default_rng(42).integers(75,180,(64,64,3),np.uint8)
    def get(kind):
        return q.profile(old.rgb_to_gray(degrade(rgb,kind,3,"a")))
    base = q.profile(old.rgb_to_gray(rgb))
    for k in ("lap","ten","sharpness"):
        assert get("gaussian_blur")[k] < base[k] < get("gaussian_noise")[k]
    assert get("salt_pepper")["impulse"] > .03
    assert get("contrast")["variance"] < base["variance"]/5
    assert get("over")["highlight"] > base["highlight"]
    assert get("uneven")["illumination"] > base["illumination"]


def test_missing_tiny_full_and_readonly():
    rgb = np.full((32,32,3),100,np.uint8)
    rgb.flags.writeable=False
    a = np.zeros(rgb.shape[:2],bool)
    assert v.features(rgb,None)[0]["leaf_mean"] is None
    assert v.features(rgb,a)[0]["mask_status"]=="unavailable"
    for u in (np.eye(32,dtype=bool),~a):
        u.flags.writeable=False
        assert v.features(rgb,u)[0]["mask_status"]=="uncertain"
    assert v.features(rgb,np.eye(32,dtype=bool))[0]["leaf_ten"] is None
    with pytest.raises(ValueError):
        v.features(rgb,a[:1])
    with pytest.raises(ValueError):
        v.regions(rgb[:,:,0],a,~a)


def test_paths_and_immutable_versions():
    for root in (old.OUTPUT,old.SOURCE,v.SECOND):
        with pytest.raises(ValueError):
            dump(root/"v2_must_not_write.json",{})
    with pytest.raises(ValueError):
        table(None,"../m01/quality.csv")
    assert old.image_id("a/x.JPG") != old.image_id("b/x.JPG")



def test_review_protects_blank_and_concurrent_changes(tmp_path):
    import csv
    from experiments.m01 import review as review
    f=tmp_path/"manual_quality_labels.csv"
    with f.open("w",encoding="utf8",newline="") as stream:
        w=csv.DictWriter(stream,fieldnames=review.HEADER)
        w.writeheader()
        w.writerow({"image_id":"fixture"})
    rows,version=review.load(f)
    with pytest.raises(ValueError):
        review.save(f,version,rows[0])
    record=dict(rows[0],reviewer="test",confidence="Thấp")
    record.update(dict.fromkeys(review.FIELDS,review.LABELS[2]))
    new=review.save(f,version,record)
    assert new!=version and review.load(f)[0][0]==record
    with pytest.raises(ValueError):
        review.save(f,version,record)
