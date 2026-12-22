"""Hồi quy sau quyết định quay lại bộ chọn cũ. Không dùng để chọn ngưỡng."""

import cv2
import pandas as pd
from modules.m04_core.noise_analysis import analyze
from modules.m04_core.safety import guarded
from modules.m04_core.config import locked
from .protocol import inputs, corrupt, W
from .data import write, m, sha


def main():
    cv2.setNumThreads(1)
    rows = []
    for i, (r, x, a, b, q) in enumerate(inputs("held")):
        g = pd.read_csv(W / "scores" / (r.image_id + ".csv"))
        for case in g[g.method == "prior"].itertuples():
            z = corrupt(x, r.image_id, case.kind, int(case.added), case.rate if case.rate else 0)
            control = g[(g.case_id == case.case_id) & (g.method == "identity")].iloc[0]
            assert sha(z.tobytes()) == control.output_hash
            # Khi V1 đã giữ nguyên, bước phủ quyết không tạo ứng viên mới.
            if case.chosen == "identity":
                decision = "identity"
                reason = "prior_identity"
                row = control.copy()
            else:
                before = m.assess_quality(z, a, "research", mask_trusted=True)
                u, p, _, after, _, trials, *_ = guarded(
                    z,
                    a,
                    b,
                    analyze(m.rgb_to_gray(z)),
                    locked(),
                    before,
                    before["policy_flags"]["blur"],
                )
                decision = p["name"]
                reason = "|".join(trials[-1]["reasons"])
                assert sha(u.tobytes()) == (
                    control.output_hash if decision == "identity" else case.output_hash
                )
                row = (
                    control.copy()
                    if decision == "identity"
                    else g[(g.case_id == case.case_id) & (g.method == "prior")].iloc[0].copy()
                )
            row["method"] = "guarded"
            row["reason"] = reason
            row["chosen"] = decision
            rows.append(row)
        if i % 5 == 4:
            print(i + 1, flush=True)
    write(W / "fallback.csv", rows)


if __name__ == "__main__":
    main()
