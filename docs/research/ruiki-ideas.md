# Danh sách ý tưởng Ruiki

## Ruiki con — dùng Ruiki từ laptop cấu hình thấp

Ghi nhận ngày 20/12/2026 · Ý tưởng, chưa triển khai.

Người dùng muốn sử dụng cùng một Ruiki trên laptop yếu hơn khi PC ở nhà có đủ tài nguyên chạy mô hình.

- PC ở nhà chạy mô hình và xử lý các tác vụ AI nặng.
- Laptop làm máy khách nhẹ cho giao diện, trò chuyện, micro và overlay. Laptop không cần nạp lại mô hình lớn.
- Khi thiết kế, cần làm rõ cách dùng chung phiên và bộ nhớ, cách xác thực thiết bị, dữ liệu nào được gửi và cách xử lý khi PC mất kết nối.
- Cần phân biệt lệnh dành cho PC và laptop để tránh thao tác nhầm máy.

Chưa chọn giao thức kết nối hoặc lên lịch triển khai.

## Ứng viên cho Ruiki Developer Agent — 20/12/2026

Trạng thái: **RESEARCH_CANDIDATE / chưa kiểm thử trên máy chủ sở hữu**. Mục tiêu là giảm công việc lặp lại của Codex khi phát triển đồng thời Ruiki và Lab.IoT. Không phải cam kết tích hợp, kết quả benchmark hay thay đổi baseline.

| Ứng viên | Vai trò dự kiến | Trạng thái |
| --- | --- | --- |
| [Qwen4-35B-A3B Fable-5 Coding Distilled GGUF](https://huggingface.co/banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF) | Backend lập trình, so sánh với Muse Glimmer 1.5 và Qwen3.5-4B hiện tại | Chưa kiểm thử |
| [DeskDive](https://github.com/lymvista/DeskDive) | Backend Computer Use tùy chọn qua MCP: quan sát màn hình, chuột/phím | Chưa kiểm thử |
| [Microsoft AI Agents for Beginners](https://github.com/microsoft/ai-agents-for-beginners) | Nguồn tham khảo kiến trúc, tool use, planning, MCP, context, memory, local agents và security; không phải LLM | Chưa rà soát chọn lọc |

### Điều kiện đánh giá

- Giữ nguyên Qwen3.5-4B và baseline; thử Glimmer 1.5 và Qwen4 Distilled như backend thay thế, không yêu cầu nạp đồng thời. Máy đích: i7-10700, 48 GB RAM, RTX 3060 8 GB, Windows.
- Qwen4 Distilled là bản tinh chỉnh cộng đồng, không phải Fable 5 chính thức. Theo model card, GGUF Q4_K_M khoảng 22 GB ngoài bảng PLE/Engram (IQ4_NL khoảng 11,5 GB hoặc Q8_0 khoảng 21,8 GB); cần kiểm tra build llama.cpp có hỗ trợ `--ple`, bộ nhớ đỉnh, offloading và tốc độ. Không coi quảng cáo dưới 9 GB RAM hay 7.000 giờ huấn luyện là đã xác minh. Rà soát nguồn gốc dữ liệu và giấy phép trước khi dùng.
- DeskDive: kiểm tra mã nguồn, giấy phép, phiên bản/hash, binary Windows và bảo mật trước khi cài; thử trong VM/sandbox với dữ liệu tổng hợp. Mặc định chỉ đọc; điều khiển phải được người dùng cho phép, có dừng khẩn, giới hạn ứng dụng và không vượt Evidence Gate. Không tự tải/cài hoặc gửi màn hình ra dịch vụ bên ngoài.
- Microsoft: ưu tiên bài 04, 07, 09, 11–13, 15, 17–18; đối chiếu với Core hiện có, chỉ tái sử dụng thành phần phù hợp và giữ nguồn/giấy phép.
- Benchmark đối sánh trên cùng tập tác vụ: đọc repo, phân tích log, sửa lỗi nhỏ qua diff, unit test và rollback; đo độ chính xác, thời gian, RAM/VRAM và lỗi safety. Không tự cấp quyền, không tự merge main, không quảng bá kết quả chưa kiểm chứng.

### Ứng viên bổ sung: Ui_Nexus_Agent (20/12/2026)

- Nguồn: [khangvicky/Ui_Nexus_Agent](https://github.com/khangvicky/Ui_Nexus_Agent), MIT theo README.
- Vai trò: cầu nối trao đổi nhiệm vụ, phản hồi và bàn giao giữa Ruiki (cần adapter riêng), Codex, Claude Code và các agent tương thích trên một máy Windows. Không phải mô hình AI hay cách tăng hạn mức token.
- Cơ chế được tác giả mô tả: Node.js 24+, MCP, mailbox cục bộ dạng file, hooks/sidecar riêng từng ứng dụng. Định tuyến theo tên chat; khả năng tương thích phụ thuộc phiên bản ứng dụng.
- **RESEARCH_CANDIDATE / chưa thử nghiệm**. Tham khảo trước kiến trúc message bus, ID phiên/tác vụ, inbox/outbox, ACK và checkpoint. Ruiki không mặc nhiên tương thích.
- Trước khi dùng: kiểm toán mã nguồn, installer, hooks và quyền truy cập session; thử trong VM với chat giả. Giới hạn workspace/agent nhận, lọc dữ liệu nhạy cảm, xác nhận trước khi gửi mã riêng tư lên dịch vụ đám mây; chống prompt injection, vòng lặp tự gửi, trùng nhiệm vụ và tiêu hao token ngoài ngân sách. Tin nhắn không cấp quyền thực thi hoặc bỏ qua Evidence Gate. Không tự cài, không Trust all hooks và không sửa cấu hình Codex/Claude trong giai đoạn nghiên cứu.
