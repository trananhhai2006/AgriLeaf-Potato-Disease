import pytest
import numpy as np
from modules import m01_quality_policy as pol
from modules import m01_quality_calibration as cal
from modules import m01_quality_v2 as v


@pytest.mark.parametrize("key,target", [
    ("dark","M2"),("bright","M2"),("low_contrast","M2/M3"),("uneven","M3"),
    ("impulse","M4"),("noise","M4"),("periodic","M5"),("blur","M6"),
    ("severe_blur","Review"),("mask","Review"),("clipping","Review")])
def test_advisory(key,target):
    d=pol.recommend({key:True})
    assert d["uncertain"] and not d["executed"]
    assert d["steps"][0]["target"]==target
    assert d["steps"][0]["acceptance"] and d["steps"][0]["reason"]
    assert d["noise_type"]=="Uncertain"


def test_priority():
    assert pol.recommend({})["state"]=="Keep"
    assert pol.recommend({},missing=True)["review_required"]
    d=pol.recommend(dict(blur=True,severe_blur=True,noise=True,dark=True))
    assert d["review_required"]
    assert [a["target"] for a in d["steps"]]==["Review","M2","M4"]
    with pytest.raises(ValueError):
        pol.recommend(dict(dark=True,bright=True))
    with pytest.raises(ValueError):
        pol.recommend({"unknown":True})


def test_global_before_leaf():
    import pandas as pd
    rng=np.random.default_rng(456)
    data=pd.DataFrame({k:rng.random(80) for k in cal.FIELDS})
    data["calibration"]=True
    data["image_id"]=list(map(str,range(80)))
    data["kind"]=["motion","cast"]*40
    data["mask_status"]="provisional"
    p,_=cal.fit(data,data,dict(blur=.1,dark=.3,bright=.7,low_entropy=5,low_contrast=.01))
    p["window"]=32
    rgb=np.zeros((8,8,3),np.uint8)
    original=v.assess(rgb,p)
    assert original["flags"]["dark"] and not original["flags"]["mask"]
    for leaf in (np.zeros((8,8),bool),np.ones((8,8),bool)):
        d=v.assess(rgb,p,leaf)
        assert d["flags"]["mask"] and d["recommendation"]["review_required"]
        assert d["metrics"]["mean"]==original["metrics"]["mean"]
