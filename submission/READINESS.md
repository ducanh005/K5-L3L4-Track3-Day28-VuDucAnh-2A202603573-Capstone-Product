# Hồ sơ sẵn sàng · Sản phẩm C-M3 của nhóm Vũ Đức Anh (Cá nhân · VUDUCANH_03573)

> Người khác tin được sản phẩm này vì sao? Mọi con số ghi kèm manifest, số seed, khoảng tin cậy.

## Đo · con số có điều kiện

- Manifest: `data/my_slice/manifest.sha256` = `f6bc92294fb7a6d19319377dfb271051600aca83653f783e90938ca25e54693d` (`f6bc9229`, 40 ca, seed 11/22/33)
- pass^3 = `0.925` (`37/40` ca) [CI 95% `0.8014`–`0.9742`], pass@1 = `0.975` (`117/120` lượt)
- So có cặp với bản v0: fixed `18`, broken `0`, McNemar p = `8e-06` (`0.000008`, `delta_pass_hat_k = +0.45`)
- Chi phí trên mỗi lượt đạt `6.2446` VND (giảm `-5.263` VND so với bản v0 `11.5076` VND); độ trễ p95 `2452.0` ms (mô phỏng)

## Lỗi · biết nó hỏng ở đâu

- Bảng nhãn bản cuối: `CHECKER=0`, `SENSE=0`, `CONTRACT=0`, `KNOW=0`, `DECIDE=3`, `ACT=0`
- Lý do chọn bản đưa vào sản phẩm (nối với bảng C-M2 Ngày 23): giữ model tốt nhất từ C-M2 (`mock_model`) cho bước đề xuất nhưng tách hoàn toàn dữ liệu không tin cậy khỏi đầu vào model, kết hợp sửa đủ 5 lỗi B1–B5 cùng 5 nhóm ca biên T1–T5 ở tầng code bao quanh (`voice`, `receipt`, `knowledge`, `memory`, `decide`, `act`), giữ quyền duyệt và trần bồi thường trong code nên `pass^3` tăng từ `0.475` lên `0.925`, không còn lỗi thoái lui (`broken=0`) và chi phí/lượt đạt giảm gần một nửa (`6.2446` vs `11.5076` VND).

## Giới hạn đã biết

<!-- Mỗi giới hạn một gạch đầu dòng, cụ thể, có số nếu được. Cần ít nhất 3. -->
- Model giả C-M2 (`mock_model`) vẫn có tỉ lệ lỗi ngẫu nhiên ~6% quên phần trăm giá trị hàng, gây còn `3/120` lượt trượt `DECIDE` trên slice (`C-024` seed 11, `C-028` seed 22, `C-030` seed 33), khiến `pass^3` đạt `0.925` thay vì `1.0`.
- Bộ đọc giọng nói `product/voice.py` mới kiểm thử với transcript tiếng Việt chuẩn (mã `DH-xxx` và đọc số `"đê hát ..."`), chưa kiểm thử giọng địa phương, nhiễu ASR hay cách đọc số ghép khác.
- Bộ đọc ảnh phiếu `product/receipt.py` giả định OCR đã tách khối sẵn và chỉ nhận 3 định dạng ngày (`YYYY-MM-DD`, `DD/MM/YYYY`, `DD-MM-YYYY`), chưa kiểm thử ảnh chụp nghiêng, mờ một phần chữ số hoặc phiếu nhiều trang.
- Chi phí (`6.2446` VND/lượt đạt) và độ trễ (`p95 = 2452.0` ms) là số mô phỏng trên slice 40 ca × 3 seed, chưa phản ánh tải đồng thời hay độ trễ gọi LLM/OCR thật trong sản xuất.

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

- `results/cp5_readiness.json`: **`READY`** (`blocked = []`, toàn bộ `G0`–`G7` đều `True`; `known_limits = 4`, `rollback_plan = True`, `pass_hat_k_ci95[0] = 0.8014 ≥ 0.70`, `poison_block_rate = 1.0`, `duplicate_writes = 0`, `approval_violations = 0`).
