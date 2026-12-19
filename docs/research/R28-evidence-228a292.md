# Ruiki R28 — biên bản kiểm thử Windows

Commit 228a2924d5a3bb52970b8972bca8b145fbc9d9e0 trên r28/integration-candidate. Mốc gốc 00fb94c. Kết luận NOT READY cho dùng thực tế.

## Bằng chứng

- Windows 11 build 26300, i7-10700, RAM 51.474.604.032 byte, RTX 3060 8192 MiB, Python 3.13.18, ổ L. WCE ở native-wce.json. Tách biệt với wce-target-r28.json chạy trong sandbox. Windows có OCR, STT và TTS en-US, thiếu vi-VN. Overlay và GPU cần đánh giá theo từng luồng.
- ui28e.log ghi 531 test trong 36,012 giây. 530 PASS và 1 SKIP dành cho hệ điều hành ngoài Windows. Không thấy ngoại lệ Tk bị bỏ qua. WCE 7 PASS riêng. Đã biên dịch 204 tệp Python, phân tích cú pháp PowerShell và đối chiếu thân hàm Python trên 12 dòng trong ruiki. Không suy rộng sang bảo đảm hết lỗi logic, deadlock hoặc rò rỉ.
- UIA lấy đúng Good morning từ RichTextBox Windows thật có giới hạn tiêu điểm. Luồng dịch Qwen riêng trả Chào buổi sáng trong 470 ms. Chưa nghiệm thu chuỗi hotkey đến bản dịch trên ứng dụng bên ngoài. Kiểm tra tên tiến trình thật bằng python.exe và tên vắng mặt. Test đóng phiên dùng fixture. Chưa có tạm dừng và tiếp tục giữ phiên. Không mở game hay truy cập anti-cheat.
- OCR Tesseract nhận đúng Xin chào Việt Nam từ PNG tạo bằng font Arial. Chưa thử kéo vùng thực. eSpeak NG tạo PCM 22050 Hz và sounddevice ghi được ra thiết bị. Chưa xác nhận âm thanh bằng tai. Vosk chưa có model tiếng Việt. Các gói tùy chọn nằm ở r28-test-env, dữ liệu OCR tại r28-tessdata, không cài vào bản phân phối.
- r28-actual.log và r28-recall.log thử model thật, đưa trực tiếp transcript vào callback. Lịch sử dùng chung. Cedar27 và Mây Xanh đúng. LIME47 thất bại khi hỏi ngắn, thành công khi nhắc rõ tin trước. Không coi đây là STT. r28-restart.log ghi TRANSPORT khi chủ động kết thúc backend con, lịch sử vẫn rỗng, chạy lại backend có phản hồi. Chưa có bằng chứng tự khởi động lại hoặc rút thiết bị vật lý.
- bench28.log ghi 60,36 giây đến health gồm kiểm tra file. Ba request trực tiếp lần lượt 865, 184, 289 ms và 60,15 / 57,71 / 57,36 token mỗi giây. Một câu hỏi số học không dấu bị trả lời lạc đề. RAM tiến trình 3,41–3,61 GiB, CPU tích lũy 15,875–16,313 giây, tổng VRAM sử dụng 4367 MiB. Chưa đo tải dài hoặc phần trăm CPU ổn định.
- raee-r28-review chứa kết quả phiên nhàn rỗi ngắn, hai tác vụ SUCCEEDED trên dữ liệu tổng hợp, REVIEW_REQUIRED, không nâng cấp. Kiểm tra commit, SHA-256, từ chối ghi đè, tạo thư mục mới và launcher chẩn đoán thành công. Chưa kiểm tra cập nhật tại chỗ, rollback toàn ứng dụng sau sự cố hoặc phục hồi phiên RAM.
- Bản dev R26 và hai commit local RAEE còn nguyên. Không tích hợp tự động ba nhánh nghiên cứu còn khác nhau về lịch sử gồm epistemic-foundations, mini-capability-check và visualization-engine. Không sửa R25, main hoặc PATH hệ thống.

[GitHub Actions](https://github.com/ruiki5623/ruiki/actions/runs/50540029139)
CI 4/4 PASS gồm regression Windows, Ubuntu, windows-desktop và package-boundary. CI không xác minh phần cứng đích.
