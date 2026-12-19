import cv2
import numpy as np
import pytest

from modules import m01_quality as old
from modules.m01_core import advanced_metrics as q


@pytest.mark.parametrize("value", [0, 120, 255])
def test_uniform(value):
    a = np.full((32, 32), value, np.uint8)
    d = q.profile(a)
    for key in ["variance","entropy","rms","lap","ten","sharpness","illumination",
                "noise_haar","noise_hp","noise_mad","noise_flat","impulse"]:
        assert d[key] == pytest.approx(0,abs=1e-14)
    assert d["black"] == int(value == 0)
    assert d["white"] == int(value == 255)
    assert d["g_norm"] is None


@pytest.mark.parametrize("a", [np.arange(9).reshape(3,3), np.array([[1]]),
    np.array([[5,2,1,0],[1,3,4,3],[3,0,3,5],[2,1,0,2]])*51,
    np.random.default_rng(5).integers(0,256,(17,23))])
def test_filters_include_edges(a):
    x = a/255.
    ref = (cv2.Laplacian(x,-1,borderType=cv2.BORDER_REFLECT_101),
           cv2.Sobel(x,-1,1,0,borderType=cv2.BORDER_REFLECT_101),
           cv2.Sobel(x,-1,0,1,borderType=cv2.BORDER_REFLECT_101))
    for fast in (True,False):
        for u,v in zip(q.derivatives(x,fast),ref):
            np.testing.assert_allclose(u,v,rtol=0,atol=1e-12)


def test_hand_and_noise():
    a = np.arange(9,dtype=np.uint8).reshape(3,3)
    lap,x,y = q.derivatives(a.astype(float),False)
    np.testing.assert_array_equal(lap,[[8,6,4],[2,0,-2],[-4,-6,-8]])
    assert x[1,1]==8 and y[1,1]==24
    d = q.profile(a)
    assert d["lap"] == pytest.approx(240/9/255**2)
    assert d["ten"] == pytest.approx((3*64+3*576)/9/255**2)
    assert d["rms"]**2 == pytest.approx(d["variance"])
    assert q.mad(np.array([1.,2,3,100])) == 1
    assert q.entropy(np.array([0,255],np.uint8))==1


@pytest.mark.parametrize("bad", [np.empty((0,4),np.uint8), np.array([[np.nan]]),
    np.array([[np.inf]]), np.array([[-2,300]]), [[1]], np.zeros((2,2,3),np.uint8)])
def test_invalid(bad):
    with pytest.raises((ValueError,TypeError)):
        q.profile(bad)


@pytest.mark.parametrize("bad", [0,2,30,4.5,True])
def test_bad_window(bad):
    with pytest.raises(ValueError):
        q.maps(np.zeros((16,16),np.uint8),window=bad)


def test_mask_support_and_light():
    rng = np.random.default_rng(29)
    a = np.full((32,32),125,np.uint8)
    m = np.zeros_like(a,bool)
    m[4:28,4:28]=True
    b = a.copy()
    b[~m] = rng.integers(0,256,(~m).sum(),np.uint8)
    for k,v in q.profile(a,mask=m).items():
        other = q.profile(b,mask=m)[k]
        if v is None:
            assert other is None
        else:
            assert v == pytest.approx(other,abs=1e-12)
    assert not q.support(m)[4,6]
    assert q.profile(a,mask=~np.ones_like(m))["mean"] is None
    assert np.isnan(q.maps(a,np.zeros_like(m),16)["entropy"]).all()
    with pytest.raises(ValueError):
        q.profile(a,mask=m[:3])
    with pytest.raises(ValueError):
        q.profile(a,mask=m.astype(np.uint8))


def test_rgb_and_illumination():
    ramp = np.tile(np.arange(0,256,2,dtype=np.uint8),(128,1))
    rgb = np.stack([ramp,ramp,np.zeros_like(ramp)],axis=-1)
    d = q.profile(ramp,rgb)
    assert d["illumination"] > .4 and d["blue"] == 0
    assert d["hue_deg"] == pytest.approx(60,abs=.1)
    assert d["highlight"] > d["white"]
    assert all(d[k]==v for k,v in old.measure(ramp).items())
    assert q.maps(ramp,window=32,stride=16)["noise"].shape == (7,7)
