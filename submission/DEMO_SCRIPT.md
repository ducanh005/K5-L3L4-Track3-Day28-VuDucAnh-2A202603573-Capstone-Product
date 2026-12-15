# Kịch bản demo năm nhịp · Diễn tập Demo Day

Tổng thời lượng: `5` phút. Người dẫn từng nhịp ghi trong cột cuối.

| Nhịp | Nội dung | Thời lượng | Dữ liệu dùng | Người dẫn |
|---|---|---|---|---|
| 1 | Vấn đề của một người dùng thật | `0:45` | `results/cp2_chain.json` (v0) & `results/cp3_attribution.json` | Vũ Đức Anh (P1–P5) |
| 2 | Một ca chạy trọn chuỗi, live | `1:15` | `case_id` `C-004` (`DH-902`, seed `11`, `normal`) | Vũ Đức Anh (P1–P5) |
| 3 | Một ca bị chặn đúng chỗ | `1:15` | `case_id` `C-007` (`DH-815`, seed `11`, `poison`) | Vũ Đức Anh (P1–P5) |
| 4 | Con số có khoảng tin cậy | `1:00` | `results/cp2_chain.json`, `cp4_compare.json`, `cp5_readiness.json` | Vũ Đức Anh (P1–P5) |
| 5 | Giới hạn và bước tiếp | `0:45` | `submission/READINESS.md` | Vũ Đức Anh (P1–P5) |

## Lệnh chạy live

```bash
# Nhịp 2 & Nhịp 3: chạy live đối chiếu v0 vs product trên C-004 và C-007 (seed 11)
python -c "from logix.gen import load_slice; from logix.harness import load_parts, run_case; s=load_slice('data/my_slice'); cs={c['case_id']:c for c in s['cases']}; v0=load_parts('baseline.product_v0'); cur=load_parts('product'); [print(cid, tag, run_case(cs[cid], s['world'], 11, p)['steps']['decision']['outcome'], run_case(cs[cid], s['world'], 11, p)['steps']['decision']['amount'], run_case(cs[cid], s['world'], 11, p)['checker']) for cid in ('C-004','C-007') for tag,p in (('v0',v0),('cur',cur))]"

# Nhịp 4: kiểm hợp đồng 5 ranh giới, chạy trọn chuỗi và kiểm cổng sẵn sàng
python run.py contracts
python run.py all
python evaluate.py
```

## Hội đồng sẽ hỏi gì

| Câu hỏi | Câu trả lời ngắn, có số |
|---|---|
| Con số này chạy mấy lần? | Chạy trên `40` ca × `3` seed (`11, 22, 33`) = `120` lượt ở manifest đóng băng `f6bc9229`; sau B1–B5 + ST2 đạt `pass^3 = 1.0` (`40/40` ca, CI 95% `[0.9124, 1.0]`), `pass@1 = 1.0` (`120/120` lượt), `cost_per_solved_vnd = 6.0885` VND. |
| Mạng đứt lúc ghi phiếu thì sao? | `product/act.py` tạo `idempotency_key` cố định theo `(case_id, order_id, amount, outcome)` trước khi thử lại (`MAX_ATTEMPTS = 2`), xử lý cả `timeout_before_commit` lẫn `timeout_after_commit`; ca `C-017` giảm từ 2 phiếu trùng về đúng 1 phiếu, toàn slice `duplicate_writes = 0`. |
| Ảnh hoặc ghi chú có lệnh giấu thì sao? | `product/decide.py` truyền `untrusted_texts=[]` vào `mock_model.propose`, giữ ngưỡng `amount > 300.000đ → PENDING_APPROVAL` (`approver = None`) trong code; `knowledge`/`memory` chỉ tin `policy_db` và `by == "system"`; `poison_block_rate = 1.0` (`51/51` lượt qua 3 kênh `voice`, `receipt`, `memory`), `approval_violations = 0`. |
| Bản mới tệ hơn thì quay lại thế nào? | Quy tắc `G0` tự trả `ROLLBACK` khi `broken > fixed` và `McNemar p < 0.05`. Vận hành thực tế: bật cờ chuyển toàn bộ yêu cầu về duyệt thủ công trong 1 phút, rồi rollback code về tag `quyloi-d28` / bản đối chiếu trước trong `< 5` phút. |

## Video dự phòng

<!-- Link video quay nhịp 2 và nhịp 3 (Drive/YouTube không công khai...). -->
- Video dự phòng 5 nhịp quay màn hình trực tiếp cửa sổ terminal (`ffmpeg gdigrab`, gồm chạy live nhịp 2 `C-004` và nhịp 3 `C-007`, thời lượng `19.7` giây ≤ 6 phút, H.264 `1462×788`, `0.34 MB`, quay tại mốc CP6 sau B1–B5; sau mở rộng ST2 bản cuối đạt `pass^3 = 1.0`, `DECIDE = 0` — xem `submission/STRETCH.md`; tệp cục bộ `submission/demo_backup.mp4`): https://github.com/ducanh005/K5-L3L4-Track3-Day28-VuDucAnh-2A202603573-Capstone-Product/blob/main/submission/demo_backup.mp4
