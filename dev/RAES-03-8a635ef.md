# RAES 03 · UI Automation và R28-NET-001

SHA kiểm thử 8a635ef7276ad7a91b7f60ea2c6aa2dee92f7b98. NOT READY. SHA trước 73d625500570774d7ff8797e836c881ea558c9c2 đã PASS CI 4/4.

- Worker kiểm tra cửa sổ kích hoạt có chứa phần tử UIA đang được chọn và kiểm tra lại tiêu điểm trước khi đọc. PASS kiểm thử từ chối handle không hợp lệ. Windows 535 PASS/536 trong 37,344 giây, một SKIP ngoài Windows. WCE 7 PASS. NOT TESTED đường thành công trên SHA này, harness không lấy được tiêu điểm ở giai đoạn thử trước commit. Không tự đọc cửa sổ khác.
- R28-NET-001 · FAIL theo báo cáo người dùng, chưa tái hiện quan hệ nhân quả với TCP TIME_WAIT. Thử ba socket IPv4 loopback riêng, gồm bind thường, bind độc quyền và một cổng ngoài dải động mặc định. Khi lắng nghe, bind độc quyền bị từ chối. Sau khi server chủ động đóng, netstat ghi TIME_WAIT PID 0 và cả bind độc quyền lẫn mặc định thành công 3/3. Không suy rộng sang mọi lỗi cổng 8080. Giữ nguyên từ chối listener thật, không dùng SO_REUSEADDR để vượt kiểm tra.
- Intent Routing · FAIL khi rà mã. Lệnh nhạc chỉ được nhận ở preview desktop, chưa đi qua bộ định tuyến từ phần nhập chữ R28. Yêu cầu mở bài hát tự nhiên cần tách tên bài khỏi lời nhờ, chỉ gửi truy vấn ra trình duyệt sau khi người dùng đồng ý. Không cho câu trả lời model hoặc transcript tự điều khiển trình duyệt.

Tiếp tục trên nhánh tích hợp với lỗi cổng và định tuyến. Chưa nghiệm thu STT, khôi phục thiết bị, tải dài và rollback.
