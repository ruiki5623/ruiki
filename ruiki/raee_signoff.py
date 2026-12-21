"""Local, evidence-bound RAEE console messages. SLEEP is scoped to this runner."""
from random import choice

REASONS = {
    "NO_IDLE_WINDOW": "Máy chưa có khoảng nghỉ phù hợp để bắt đầu.",
    "STOPPED_BY_OWNER": "Đã dừng theo yêu cầu.",
    "QUEUE_INCOMPLETE": "Hàng đợi chưa hoàn tất. Cần kiểm tra các lượt chạy trước khi thử lại.",
    "CANCELED_DEADLINE": "Đã hết thời gian chạy.",
    "CANCELED_DISK": "Dung lượng trống dưới mức yêu cầu.",
    "CANCELED_DISK_TELEMETRY": "Không kiểm tra được dung lượng trống.",
    "CANCELED_JOB_OBJECT": "Không thiết lập được giới hạn tài nguyên trên Windows.",
    "CANCELED_RESOURCE_OR_ACTIVITY": "Điều kiện tài nguyên hoặc hoạt động trên máy đã thay đổi.",
    "CANCELED_MEMORY": "Đã chạm giới hạn bộ nhớ.",
    "SUPERVISOR_FAILED": "Bộ giám sát gặp lỗi.",
    "WORKER_FAILED": "Tiến trình thử nghiệm gặp lỗi.",
    "WORKER_EXITED": "Tiến trình thử nghiệm đã thoát trước khi trả kết quả.",
    "WORKER_OR_TELEMETRY_FAILED": "Tiến trình thử nghiệm hoặc bộ đo gặp lỗi.",
}


def signoff(outcome, mode, *, saved, hour, elapsed):
    status = outcome["status"]
    decision = outcome.get("proposal", outcome.get("evidence", {}).get("proposal", {})).get("decision")
    complete = status == "REVIEW_REQUIRED"
    if complete:
        lines = ["Đã chạy xong thử nghiệm. Kết quả cần được xem xét."]
        if decision == "REJECT":
            lines.append("Đề xuất không đạt tiêu chí đánh giá.")
        elif decision == "REVIEW_CANDIDATE":
            lines.append("Đề xuất đủ điều kiện để xem xét, chưa được áp dụng.")
    else:
        lines = [REASONS.get(status, "Chưa xác nhận được kết quả.")]
    if outcome.get("checkpoint_saved") is True:
        lines.append("Có tiến độ đã lưu trong raee-queue.json.")
        if outcome.get("resumable") is True:
            lines.append("Có thể chạy lại với --queue và cùng cấu hình khi đủ điều kiện.")
    lines.append("Đã lưu báo cáo cục bộ vào raee-latest.json." if saved
                 else "Chưa xác nhận lưu được báo cáo lần này. Hãy kiểm tra thư mục đầu ra.")
    lines.append("Phiên tự hành đã kết thúc.")
    if mode == "semi":
        lines.append(choice(("Khi cần, cứ gọi Ruiki nhé.", "Ruiki nghỉ một chút nhé.")))
    elif mode == "on":
        if not saved or not complete or decision == "REJECT":
            lines.append("Khi bạn sẵn sàng, mình cùng xem lại nhé.")
        elif elapsed >= 3600:
            lines.append("Phiên này kéo dài ít nhất một tiếng rồi, Ruiki nghỉ một chút đây.")
        else:
            lines.append(choice(("Ruiki đi ngủ đây. Cần thì gọi mình nhé!",
                                 "Đến lượt Ruiki nghỉ rồi. Hẹn gặp lại nhé!")))
        if hour >= 23 or hour < 5:
            lines.append("Nếu bạn vẫn còn thức thì cũng nhớ nghỉ ngơi nhé.")
    lines.append("RAEE: SLEEP")
    return "\n".join(lines)
