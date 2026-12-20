"""Hợp đồng tính toán M2 trên ma trận không nhãn."""
import json

import cv2
import numpy as np
import pytest

from experiments.m02.alternatives import cluster, grouped_leaf, grab, watershed
from experiments.m02.design import group_split
from modules import m02_point_piecewise as api, m01_quality as m
from modules.m02_core import correction, leaf, lesions
from modules.m02_core.config import PATH, checked, settings, choose
from modules.m02_core.point_operations import clean, fill_holes


def sample():
    """Lá xanh, vùng tối xanh và ba điểm màu ấm, nền trung tính."""
    x = np.full((96,96,3),155,np.uint8)
    x[12:84,12:84] = (75,143,50)
    x[12:48,12:48] = (39,72,25)
    x[55:67,55:67] = (142,64,26)
    return x


def test_configuration_isolated():
    doc = json.loads(PATH.read_text())
    assert checked(doc) == settings() == choose(settings())
    doc["parameters"]["lesion"]["hue"] = 99
    with pytest.raises(ValueError):
        checked(doc)
    assert settings()["lesion"]["hue"] == 25
    for k in [np.nan,np.inf,False]:
        cfg = settings()
        cfg["leaf"]["fraction"] = k
        with pytest.raises(ValueError):
            choose(cfg)


def test_group_split_transitive():
    groups, pairs = group_split(["a","b","c","d"],[0,15,255,65535],[False,False,True,False])
    assert groups[:3] == ["held"]*3 and groups[3] != "held" and len(pairs)==2


@pytest.mark.parametrize("bad",[np.zeros((7,16,3),np.uint8),np.zeros((32,32),np.uint8),
                                np.full((8,8,3),np.nan),np.full((8,8,3),np.inf),None])
def test_api_invalid(bad):
    with pytest.raises((ValueError,TypeError)):
        api.process_image(bad)


@pytest.mark.parametrize("value",[0,127,255])
def test_missing_leaf(value):
    x = np.full((64,64,3),value,np.uint8)
    r = api.process_image(x)
    assert r["severity_pct"] is None and r["review_required"] and r["gamma"] == 1
    assert not r["lesion_mask"].any() and r["m03"] == "review"
    assert np.array_equal(r["rgb"],x)


@pytest.mark.parametrize("space",["RGB","Y","V","L"])
def test_identity_and_distances(space):
    x = sample()
    out = correction.correct(x,1.,space)
    assert np.array_equal(x,out) and not np.shares_memory(x,out)
    mask = np.ones(x.shape[:2],bool)
    d = correction.distances(x,out,mask)
    assert d["delta_e"] == d["hue_shift"] == d["clip_gain"] == 0
    assert d["gradient_ratio"] == d["edge_ratio"] == d["noise_ratio"] == 1
    assert correction.correct(x,.7,space).mean()>x.mean()


def test_refuse_color_or_new_alert():
    x = sample()
    mask = np.ones(x.shape[:2],bool)
    r = dict(quality_metrics={k:dict(mean=.3) for k in ("leaf","global")},policy_flags={})
    t = dict(r,policy_flags={"noise":True})
    _,reasons = correction.assess_candidate(x,255-x,mask,settings(),r,t)
    assert {"noise","delta_ab"} <= set(reasons)


def test_otsu_lut_and_empty():
    x = np.array([[0,0,20],[20,200,250]],np.uint8)
    assert api.otsu(x) == cv2.threshold(x,0,255,cv2.THRESH_OTSU)[0] == 20
    for g in api.GAMMAS:
        assert np.array_equal(api.gamma_correct(x,g),cv2.LUT(x,correction.TABLES[g]))
    assert correction.propose(correction.candidates(x,x>250,settings()),settings()) == 1


def test_group_and_distance():
    x = np.array([[0,0],[0,2],[10,10],[10,12]],np.float32)
    idx,c = cluster(x,2)
    assert sorted(c.tolist()) == [[0,1],[10,11]]
    assert np.array_equal(idx,((x[:,None]-c)**2).sum(2).argmin(1))
    assert np.array_equal(idx,cluster(x,2)[0])
    with pytest.raises(ValueError):
        cluster(x,5)


@pytest.mark.parametrize("shape",["rect","ellipse","cross"])
def test_morphology(shape):
    a = np.zeros((25,25),bool)
    a[4:20,4:20] = True
    a[8:12,8:12] = False
    a[0,0] = True
    assert fill_holes(a).sum()==257
    out = clean(a,3,shape=shape,largest=True)
    assert out[9,9] and not out[0,0]
    assert leaf.compare(out,out)["boundary_f1"]==1
    with pytest.raises(ValueError):
        leaf.compare(a,a[:3])


def test_invalid_mask_and_severity():
    x = sample()
    a = np.ones((96,96),bool)
    assert leaf.reliability(x,m.rgb_to_gray(x),a,settings())["status"]=="uncertain"
    assert api.severity(~a,a) is None
    assert api.severity(a[:2],np.eye(2,96,dtype=bool))==pytest.approx(200/192)
    for bad in [a[:2],a.astype("uint8")]:
        with pytest.raises(ValueError):
            lesions.refine(a,bad,a,settings()["lesion"])


def test_rim_stem_vein_and_small_strong_core():
    mask = np.zeros((50,50),bool)
    mask[4:46,4:46] = True
    seed = np.zeros_like(mask)
    seed[9:12,10:36] = seed[30:46,20:23] = seed[4:6,20:30] = True
    seed[20:23,4:7] = seed[20:23,27:30] = True
    strong = np.zeros_like(mask)
    strong[20:23] = True
    z,counts = lesions.refine(seed,mask,strong,dict(settings()["lesion"],kernel=1,min_area=10))
    assert counts["thin"]==2 and counts["rim"]==1 and counts["rescued"]==2
    assert z.sum()==18 and not (z & ~mask).any()
    assert lesions.regions(z)["areas"]==[9,9]


def test_texture_shadow_and_spot():
    x = sample()
    y = m.rgb_to_gray(x)
    mask = leaf.segment(x,settings()["leaf"])
    z,_ = lesions.detect(x,y,mask,settings()["lesion"])
    assert z[60,60] and not z[25,25] and not (z & ~mask).any()
    assert np.isclose(lesions.texture(y)[0][55,55],y[52:59,52:59].var(),atol=.01)
    assert not ((watershed(x,z)>0)&~z).any()
    assert np.array_equal(grab(x,~np.ones_like(z)),np.zeros_like(z))
    assert grouped_leaf(x,"lab",3)[60,60]


def test_api_reproducible_across_identifiers():
    x = sample()
    saved = x.copy()
    a = api.process_image(x,image_id="A")
    b = api.process_image(x,"research",image_id="B")
    assert np.array_equal(x,saved) and len(a["gamma_trials"])==10
    for field in ["leaf_mask","roi_mask","lesion_mask","rgb","gray","overlay"]:
        assert np.array_equal(a[field],b[field])
    assert np.array_equal(a["gray"],m.rgb_to_gray(a["rgb"]))
    assert a["gamma"]==b["gamma"] and b["m1_after"]["mode"]=="research"
    assert not (a["lesion_mask"] & ~a["leaf_mask"]).any()
