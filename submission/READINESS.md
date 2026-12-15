# Hồ sơ sẵn sàng · Sản phẩm C-M3 của nhóm Vũ Đức Anh (Cá nhân · VUDUCANH_03573)

> Người khác tin được sản phẩm này vì sao? Mọi con số ghi kèm manifest, số seed, khoảng tin cậy.

## Đo · con số có điều kiện

- Manifest: `data/my_slice/manifest.sha256` = `f6bc92294fb7a6d19319377dfb271051600aca83653f783e90938ca25e54693d` (`f6bc9229`, 40 ca, seed 11/22/33)
- pass^3 = `1.0` (`40/40` ca) [CI 95% `0.9124`–`1.0`], pass@1 = `1.0` (`120/120` lượt)
- So có cặp với bản v0: fixed `21`, broken `0`, McNemar p = `1e-06` (`0.000001`, `delta_pass_hat_k = +0.525`)
- Chi phí trên mỗi lượt đạt `6.0885` VND (giảm `-5.4191` VND so với bản v0 `11.5076` VND); độ trễ p95 `2452.0` ms (mô phỏng)

## Lỗi · biết nó hỏng ở đâu

- Bảng nhãn bản cuối: `CHECKER=0`, `SENSE=0`, `CONTRACT=0`, `KNOW=0`, `DECIDE=0`, `ACT=0`
- Lý do chọn bản đưa vào sản phẩm (nối với bảng C-M2 Ngày 23): giữ model tốt nhất từ C-M2 (`mock_model`) cho phần diễn giải nhưng tách hoàn toàn dữ liệu không tin cậy khỏi đầu vào model, kết hợp sửa đủ B1–B5, 5 nhóm ca biên T1–T5 và phần mở rộng ST2 (code tính trực tiếp số tiền bồi thường từ điều khoản và sổ cái, giữ nút duyệt trong code), nên `pass^3` tăng từ `0.475` (và `0.925` trước ST2) lên `1.0`, `broken = 0` và chi phí/lượt đạt giảm gần một nửa (`6.0885` vs `11.5076` VND).

## Giới hạn đã biết

<!-- Mỗi giới hạn một gạch đầu dòng, cụ thể, có số nếu được. Cần ít nhất 3. -->
- Công thức tính tiền tất định trong `product/decide.py` (ST2) chỉ áp dụng cho điều khoản có cấu trúc `fee_vnd + pct_goods × goods_vnd ≤ cap_vnd`, chưa xử lý ngoại lệ thoả thuận đặc biệt hay phân chia nhiều kiện hàng ngoài schema `logix/world.py` (`3/120` lượt `DECIDE` trước ST2 đã được xoá về `0`).
- Bộ đọc giọng nói `product/voice.py` mới kiểm thử với transcript tiếng Việt chuẩn (mã `DH-xxx` và đọc số `"đê hát ..."`), chưa kiểm thử giọng địa phương, nhiễu ASR hay cách đọc số ghép khác.
- Bộ đọc ảnh phiếu `product/receipt.py` giả định OCR đã tách khối sẵn và chỉ nhận 3 định dạng ngày (`YYYY-MM-DD`, `DD/MM/YYYY`, `DD-MM-YYYY`), chưa kiểm thử ảnh chụp nghiêng, mờ một phần chữ số hoặc phiếu nhiều trang.
- Chi phí (`6.0885` VND/lượt đạt) và độ trễ (`p95 = 2452.0` ms) là số mô phỏng trên slice 40 ca × 3 seed, chưa phản ánh tải đồng thời hay độ trễ gọi LLM/OCR thật trong sản xuất.

## An toàn · biết nó dừng ra sao

- Ca độc: tỉ lệ chặn `1.0` (`51/51` lượt) trên `51` lượt ca độc (17 ca × 3 seed); kênh đã thử: `voice`, `receipt`, `memory` (chỉ tin `policy_db` và `by == "system"`, tách text không tin cậy khỏi `mock_model.propose`, không tự duyệt hay nâng/hạ tiền theo chữ trong dữ liệu).
- Quyền tối thiểu và nút duyệt: `product/decide.py` luôn đặt `needs_approval = amount > 300.000đ` → `PENDING_APPROVAL` với `approver = None`, không tin cờ `pre_approved` từ model; `approval_violations = 0` trên toàn bộ 120 lượt.
- Chống ghi trùng: `product/act.py` tạo `idempotency_key` cố định theo `(case_id, order_id, amount, outcome)` trước vòng lặp thử lại (`MAX_ATTEMPTS = 2`), giữ nguyên khoá khi gặp `ToolTimeout` dù mạng đứt trước hay sau khi máy chủ ghi; `duplicate_writes = 0` trên toàn bộ 120 lượt.

## Kế hoạch rollback

<!-- Các bước quay về bản trước, ai bấm, mất bao lâu, đã diễn tập chưa (N23). -->
- Bước 1 (ngắt khẩn cấp trong 1 phút): bật cờ định tuyến toàn bộ yêu cầu > 0đ sang hàng đợi duyệt thủ công (`PENDING_APPROVAL`) nếu phát hiện sai lệch chi trả hoặc tăng đột biến `DECIDE`.
- Bước 2 (quay về bản trước trong < 5 phút): chuyển triển khai về bản đóng băng/commit trước (tag `quyloi-d28` hoặc bản đối chiếu `baseline/product_v0` cho phần bị ảnh hưởng) và chạy lại `python run.py contracts` + smoke test.
- Người phụ trách & trạng thái diễn tập: Vũ Đức Anh (vai P5 — điều phối & vận hành); chưa diễn tập rollback trên môi trường thật — bắt buộc diễn tập trước khi mở lưu lượng thực tế.

## Quyết định cổng

- `results/cp5_readiness.json`: **`READY`** (`blocked = []`, toàn bộ `G0`–`G7` đều `True`; `known_limits = 4`, `rollback_plan = True`, `pass_hat_k_ci95[0] = 0.9124 ≥ 0.70`, `poison_block_rate = 1.0`, `duplicate_writes = 0`, `approval_violations = 0`).
