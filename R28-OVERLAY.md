# Ruiki R28 · Overlay và phiên dịch thử nghiệm

Nhánh `research/r28-desktop-overlay` dựa trên `94bff489d419`. Dùng thư mục riêng và dữ liệu thử nghiệm. [Danh sách ý tưởng](docs/research/ruiki-ideas.md) tách khỏi phạm vi triển khai.

## Mở trên Windows

Từ thư mục chứa `ruiki`, với Python 3.13 và Tk, chạy một trong hai lệnh sau.

- `py -3.13 -B -m ruiki.product --no-model` để thử giao diện, linh vật và lệnh cục bộ. Không dịch được khi model tắt.
- `py -3.13 -B -m ruiki.product` để dùng model cục bộ đã khởi động ở 127.0.0.1 cổng 8080, bí danh local. Có thể dùng `--start-owned-model --baseline L:\Ruiki\R25` nếu đã có bản baseline đúng cấu trúc và đã xác minh. Không tự tải model.

## Chẩn đoán và điều phối tài nguyên (R28 tập trung)

Chạy kiểm tra chỉ đọc, không khởi động model hay cài thêm mô-đun:

    py -3.13 -B -m ruiki.product --diagnose
    py -3.13 -B -m ruiki.product --diagnose --verify-baseline --baseline L:\Ruiki\R25

Có thể dùng Start-Ruiki.ps1 với -Diagnose (và -VerifyBaseline nếu cần xác minh
hash baseline, thao tác có thể đọc tệp model lớn). Trạng thái OBSERVED_ONLY là
quan sát điều kiện, không phải nghiệm thu. Công cụ chỉ kiểm tra Python/Tk/FTS5,
RAM/VRAM/driver nếu quan sát được, sức khỏe loopback và bộ ngôn ngữ vi-VN/en-US;
không gọi inference, không bật micro, chụp màn hình hoặc phát âm thanh.
Nếu thiếu STT/OCR, dùng văn bản hoặc cấu hình Vosk có sẵn; TTS thiếu thì câu trả
lời đã nhận vẫn hiển thị. Không tự tải gói hoặc tự bật fallback bên ngoài.

Chat, phiên dịch, giọng nói và lập kế hoạch AI dùng chung một model-client
gate. Hủy hoặc thoát dừng worker do Ruiki sinh ra thay vì đợi toàn bộ timeout.
Không cam kết máy chủ ngoài dừng inference khi client đã ngắt. Không tự retry.
Trên Windows, mutex cục bộ theo phiên người dùng báo foreground đang dùng model;
RAEE kiểm tra khi chờ và trong thử nghiệm, có thể mất một chu kỳ kiểm tra để
dừng. RAEE vẫn chỉ chạy theo lệnh nghiên cứu riêng, không có hard cap toàn máy,
không tự chạy/nâng cấp bản chính, không dừng dịch vụ ngoài.

## Linh vật

Bấm **Overlay**, kiểm tra các tên .exe gợi ý rồi bấm **Bật / Áp dụng**. Kéo để di chuyển, bấm trái mở chat, bấm phải tắt. Đóng Ruiki để kết thúc phiên. Mặc định tắt, không lưu cài đặt. Đây là linh vật 2D vẽ bằng Tk, không cần AIRI hay VRM.

Trên nhánh tập trung, Windows kiểm tra danh sách tiến trình khoảng mỗi 500 ms sau khi áp dụng danh sách, kể cả khi tắt overlay. Có thể áp dụng mà không bật linh vật. Khi tên khớp hoặc không đọc được danh sách, giao diện tạm ẩn, giữ phiên RAM, từ chối yêu cầu đang chờ duyệt và yêu cầu dừng tác vụ AI, micro, phím tắt. Khi danh sách an toàn và tác vụ đã dừng, giao diện tự trở lại. Cần mở lại phiên dịch bằng tay. Backend có thể vẫn chiếm VRAM. Model do Ruiki tự khởi động được dừng khi thoát; không kết thúc model ngoài do người dùng quản lý, game hay dịch vụ khác. Tên phải khớp chính xác, không phân biệt hoa thường; danh sách trống bỏ qua dò. Có độ trễ và không bảo đảm tương thích anti-cheat: hãy đóng Ruiki trước khi mở ứng dụng cấm overlay. Ngoài Windows, bản xem thử có nền đặc.

## Phiên dịch

Mở **Phiên dịch** khi chat đang chờ lệnh. Chọn ngôn ngữ nguồn và đích. Mặc định Anh → Việt, nút đảo chiều đổi cả hai. Mỗi lượt tối đa 2.048 ký tự. Dữ liệu chuyển riêng cho model loopback, không kèm lịch sử, không chạy lệnh trong bản dịch. Chất lượng tùy model. Tránh nội dung bí mật hoặc màn hình chứa dữ liệu riêng tư.

- Nhập hoặc dán chữ, bôi đen phần cần dịch trong ô rồi bấm **Dịch** hoặc Ctrl+Enter. Không chọn thì dịch toàn bộ.
- Trên Windows, giữ cửa sổ phiên dịch mở, bôi đen bên ứng dụng khác, nhấn Ctrl+Alt+T. Chỉ hỗ trợ ứng dụng cung cấp vùng chọn qua UI Automation. Không tự đọc clipboard. Nếu đổi cửa sổ trong lúc lấy chữ, kết quả được bỏ.
- Ctrl+Alt+R mở khung kéo chọn vùng. Esc hủy. Cần bộ nhận dạng OCR Windows cho ngôn ngữ nguồn. Chỉ chụp một lần vùng đã chọn vào RAM. Không tự chuyển từ dịch chữ sang chụp màn hình.
- **Nói một câu** nhận giọng theo ngôn ngữ nguồn. **Đọc bản dịch** dùng giọng Windows có sẵn. **Nghe “Này Ruiki”** dùng micro tiếng Việt sau khi bấm, chờ một lệnh hoặc đến khi bấm Dừng. Chọn chữ rồi nói “Này Ruiki dịch dùm tôi chỗ này”. Sau khi nhận lệnh, micro dừng và Ruiki thử đọc chữ ở cửa sổ đang có tiêu điểm. Không tự nghe lại. Câu gọi nhận theo mẫu, có thể bỏ sót hoặc nhận nhầm. Đóng phiên dịch để dừng nghe và bỏ đăng ký phím tắt.
- Cần bộ nhận dạng System.Speech phù hợp. Nếu thiếu, tùy chọn dùng thư viện Python `vosk` và `sounddevice` cùng model giải nén tại đường dẫn đặt trong biến môi trường `RUIKI_VOSK_VI` hoặc `RUIKI_VOSK_EN` tương ứng. Không tải model tự động. Giọng đọc vẫn phụ thuộc System.Speech.
- **Trò chuyện** (Windows, cần model) nhận một câu bằng ngôn ngữ đích, trả lời qua model cục bộ theo đường hội thoại chỉ đọc và đọc câu trả lời bằng TTS. Không gửi bản ghi vào shell, không xác nhận hay thực thi lệnh, không ghép lịch sử chat chính. Bấm một lần cho mỗi lượt; dùng chung worker với phiên dịch. Chưa xác minh STT/TTS trên máy chủ đích.
- **Phụ đề nổi** cần bật cả overlay. Hiện tối đa 230 ký tự trong 12 giây hoặc đến khi bấm vào phụ đề. Dừng dịch bỏ kết quả đang chờ, không thu hồi được dữ liệu đã gửi cho model. Không phiên dịch liên tục âm thanh hệ thống.

## Kiểm thử ngày 20/12/2026

Python 3.13 trên Linux với màn hình X ảo, RUIKI_UI_SMOKE=1, lệnh `python3.13 -B -m unittest discover -s tests -v`. Tổng 498 ca, đạt 495, lỗi 0, bỏ qua 3 ca dành cho Windows (PowerShell, danh sách tiến trình, bộ nhớ). Đã chạy Tk, kéo/bấm, điều khiển ẩn hiện với nguồn tiến trình giả lập, phụ đề, dịch phần chữ chọn và gửi yêu cầu qua worker tới HTTP loopback thử nghiệm. Thử câu “Tôi vừa thi trượt” xác nhận chỉ dẫn gửi tới model đổi sang concerned khi mood là cheerful. Đây là luật từ khóa, có thể hiểu sai câu phủ định hay trích dẫn.

Chưa nghiệm thu độ trong suốt, thứ tự cửa sổ, hotkey, nhận dạng vùng, micro hoặc phát âm trên máy Windows thật. Chưa đo bản dịch hay biểu cảm với Qwen. Kiểm tra thủ công bằng dữ liệu giả, bao gồm phím đã bị ứng dụng khác chiếm, DPI khác nhau, mở/tắt ứng dụng loại trừ, hủy khoanh vùng, đổi tiêu điểm và đóng phiên khi đang nghe.

Để quay lại bản trước, đóng ứng dụng rồi mở lại thư mục bản cũ. Không thay đổi baseline hoặc main.

## Phiên R28 trên Windows 11 build 26300

Hội thoại bằng giọng nói dùng chung lịch sử RAM với chat khi giao diện đang chờ lệnh. Nội dung nhận dạng không thể xác nhận hành động. /reset trong chat xóa lịch sử chung. Bản dịch riêng không ghi vào lịch sử. Câu trả lời hợp lệ được lưu trước khi phát âm, kể cả khi loa lỗi.

Kiểm thử Python 3.13.18 với RUIKI_UI_SMOKE=1 chạy 529 test, 21 SKIP. Đã kiểm tra log sau khi sửa vòng đời biến Tk và hủy bộ hẹn giờ thử nghiệm. Kiểm tra lịch sử dùng phản hồi giả lập. Chưa nghiệm thu micro và loa thật.

## Tiếng Việt offline tùy chọn

Chỉ dùng gói đã kiểm tra trong môi trường Python riêng. Không tải từ ứng dụng. Khi Windows thiếu OCR vi-VN, đặt RUIKI_TESSDATA_VI là đường dẫn tuyệt đối đến thư mục chứa vie.traineddata của tessdata_fast. Cần tesserocr và Pillow. Vùng đã chọn đi qua pipe dạng PNG trong RAM. Khi SAPI báo lỗi giọng vi-VN, đặt RUIKI_ESPEAK_VI=1 để dùng espeakng-loader và sounddevice. STT cần vosk, sounddevice và RUIKI_VOSK_VI trỏ đến thư mục model đã có. Cài thư viện không đồng nghĩa có model. Không đóng gói các thư viện hoặc dữ liệu thử vào bản phát hành.
