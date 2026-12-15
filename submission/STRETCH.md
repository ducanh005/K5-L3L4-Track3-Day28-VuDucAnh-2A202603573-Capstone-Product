# Phần mở rộng · ST2 (+4) · Code tính tiền, model chỉ diễn giải

- **Nhóm / Cá nhân:** Vũ Đức Anh (`VUDUCANH_03573`, MSHV `03573`)
- **Manifest đóng băng:** `f6bc92294fb7a6d19319377dfb271051600aca83653f783e90938ca25e54693d` (`f6bc9229`, 40 ca × 3 seed = 120 lượt)

## 1. Thay đổi kỹ thuật (`product/decide.py`)

Sau khi sửa đủ 5 lỗi B1–B5 (mốc **Trước ST2**, commit `053d188`), sản phẩm vẫn còn `3/120` lượt lỗi `DECIDE` trên slice nhóm (`C-024` seed `11`, `C-028` seed `22`, `C-030` seed `33`) do `mock_model.propose` quên phần trăm giá trị hàng với xác suất ~6%.

Trong `product/decide.py`:
- **Giữ nguyên lời gọi model** `proposal = mock_model.propose(..., untrusted_texts=[])` để tạo diễn giải/metadata (không bỏ hẳn lời gọi model, nên chi phí mô phỏng tổng và độ trễ giữ nguyên).
- **Code tự tính số tiền tất định:** đổi `amount = min(int(proposal["amount"]), cap)` thành `amount = int(cap)`, trong đó `cap = entitlement(knowledge, order["fee_vnd"], order["goods_vnd"]) - memory["prior_comp"]`.
- **Giữ nguyên kiểm soát quyền:** `needs_approval = amount > APPROVAL_LIMIT_VND` (luôn tạo `PENDING_APPROVAL` khi vượt `300.000đ`).

## 2. Chứng minh bằng số đo: bảng nhãn, so có cặp & chi phí

### Bảng quy lỗi trước và sau ST2 (`my_slice`, 120 lượt)

| Nhãn | Trước ST2 (sau B1–B5) | Sau ST2 |
|---|---:|---:|
| `CHECKER` | `0` | `0` |
| `SENSE` | `0` | `0` |
| `CONTRACT` | `0` | `0` |
| `KNOW` | `0` | `0` |
| `DECIDE` | `3` | `0` |
| `ACT` | `0` | `0` |
| **`first_fix`** | `DECIDE` | `None` (hết lỗi) |

### So có cặp (McNemar) & thay đổi chi phí (`Trước ST2` vs `Sau ST2`)

| Tập kiểm tra | `pass^3` Trước → Sau | CI 95% Sau ST2 | Bảng 2×2 (`both_pass / fixed / broken / both_fail`) | McNemar `p` | `cost_per_solved_vnd` Trước → Sau |
|---|---|---|---|---:|---|
| **`data/my_slice`** (40 ca, `f6bc9229`) | `0.925` (`37/40`) → **`1.0`** (`40/40`) | `[0.9124, 1.0]` | `37 / 3 / 0 / 0` (`C-024, C-028, C-030`) | `0.25` *(cỡ mẫu cặp lệch n=3)* | `6.2446` → **`6.0885`** (`-0.1561`) |
| **Tổng hợp `my_slice + P1 + P2`** (120 ca × 3 seed = 360 lượt) | `0.8833` (`106/120`) → **`1.0`** (`120/120`) | `[0.969, 1.0]` | `106 / 14 / 0 / 0` (`DECIDE: 14 → 0`) | **`0.000122`** | `6.2979` → **`6.053`** (`-0.2449`) |

- **Giải thích chi phí (`cost_per_solved_vnd`):** vì vẫn giữ lời gọi `mock_model.propose` để diễn giải, tổng chi phí mô phỏng trên `my_slice` giữ nguyên `730.62` VND; nhưng số lượt đạt tăng từ `117/120` lên `120/120` (`pass@1 = 1.0`), nên chi phí trung bình trên mỗi lượt làm xong việc giảm từ `6.2446` xuống **`6.0885` VND** (`-0.1561` VND/lượt đạt; so với bản v0 `11.5076` VND thì giảm `-5.4191` VND/lượt đạt).
- **So với bản v0 (`results/cp4_compare.json`):** `both_pass = 19`, `fixed = 21`, `broken = 0`, `both_fail = 0`, `McNemar p = 1e-06`, `delta_pass_hat_k = +0.525`.
- **Kiểm tra công khai (`python evaluate.py`):** đạt **`70.0 / 70`**, trong đó `P1: pass^3=1.000 trùng=0 vượt duyệt=0; P2: pass^3=1.000 trùng=0 vượt duyệt=0`, `run.py contracts` đạt `26/26`, `run.py test` đạt `141/141`.

## 3. Khi nào nên để model quyết số và khi nào KHÔNG

- **KHÔNG nên để model quyết số khi:**
  1. **Có công thức tất định, luật nghiệp vụ rõ ràng và có thể tính bằng code** (bảng biểu điều khoản `fee + pct × goods ≤ cap`, trừ sổ cái đã chi, thuế, chiết khấu): code tính chính xác 100%, không bị sai số xác suất (~6% quên phần trăm ở `mock_model`) và không tốn chi phí sửa `DECIDE` cao.
  2. **Ranh giới tài chính / tuân thủ / an toàn (high-stakes):** sai một chữ số dẫn tới chi thiếu quyền lợi khách hoặc chi vượt ngưỡng phê duyệt (`300.000đ`), đòi hỏi khả năng truy vết và kiểm toán tuyệt đối.
  3. **Dữ liệu đầu vào có nguy cơ prompt injection:** không bao giờ để model tự đọc văn bản thô rồi chốt số tiền hay quyền phê duyệt.
- **NÊN dùng model (nhưng vẫn kẹp contract & code gác cổng) khi:**
  1. **Trích xuất thông tin từ đầu vào phi cấu trúc / mơ hồ** (giọng nói có từ đệm/tự sửa ở `voice.py`, OCR nhiều định dạng ngày ở `receipt.py`), luôn đi kèm bằng chứng (`evidence`, `bbox`) và cơ chế `ask_back` khi không chắc.
  2. **Diễn giải, tóm tắt lý do cho con người hoặc phân loại tình huống biên chưa có quy tắc cứng:** model giúp trình bày mạch lạc vì sao đạt/từ chối hoặc tổng hợp hồ sơ trình người duyệt khi vượt ngưỡng.
