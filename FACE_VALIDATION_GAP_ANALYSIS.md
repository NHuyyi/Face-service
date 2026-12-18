Bản hiện tại thêm mục portrait cho sàng lọc chung, tổng cộng 62 mục với 29 mục bật trên cổng 8000. Chưa phân loại riêng từng loại mô phỏng. Xem [báo cáo mới](FACE_VALIDATION_REPORT.md). Bảng sau là kết quả trước thay đổi này.

# Mức độ hoàn thiện ngày 18/12/2026

GET công bố 61 mục, gồm 20 mục bắt buộc mặc định và 41 mục tắt. Trong số 61 mục, 39 mục có logic không phụ thuộc classifier bổ sung, kể cả yêu cầu thử thách. 8 mục dùng ba model đã chạy thử, 14 mục chỉ có giao diện ONNX. Ngoài danh mục còn 23 yêu cầu chưa có bộ phát hiện riêng.

PASS ở cột kết quả cho biết API trả đúng mã trong kịch bản tổng hợp, với detector giả lập. Với 8 mục AI đã chạy, chưa có tập đối chứng đủ nhãn để xác nhận độ chính xác. Thử thách chỉ trả yêu cầu khi dùng ảnh tĩnh.

| STT | Chức năng | Mã lỗi | Đã code | Model thật | Đã test | Bật mặc định | Kết quả |
|---:|---|---|---|---|---|---|---|
|1|file|MISSING_FILE|Có|—|API giả lập|Có|PASS|
|2|upload|IMAGE_TOO_LARGE|Có|—|API giả lập|Có|PASS|
|3|decode|INVALID_IMAGE|Có|—|API giả lập|Có|PASS|
|4|pixels|IMAGE_TOO_LARGE|Có|—|API giả lập|Có|PASS|
|5|frames|MULTI_FRAME_IMAGE|Có|—|API giả lập|Có|PASS|
|6|format|UNSUPPORTED_FORMAT|Có|—|API giả lập|Có|PASS|
|7|type|INVALID_FILE_TYPE|Có|—|API giả lập|Có|PASS|
|8|color|GRAYSCALE_IMAGE|Có|—|API giả lập|Không|PASS|
|9|opaque|TRANSPARENT_IMAGE|Có|—|API giả lập|Không|PASS|
|10|detection|NO_FACE|Có|SCRFD|API giả lập|Có|PASS|
|11|count|MULTIPLE_FACES|Có|SCRFD|API giả lập|Có|PASS|
|12|bbox|INVALID_FACE_BBOX|Có|—|API giả lập|Có|PASS|
|13|landmarks|INVALID_LANDMARKS|Có|—|API giả lập|Có|PASS|
|14|alignment|ALIGNMENT_FAILED|Có|—|API giả lập|Có|PASS|
|15|face_min_side|FACE_TOO_SMALL|Có|—|API giả lập|Có|PASS|
|16|eye_distance|FACE_TOO_SMALL|Có|—|API giả lập|Có|PASS|
|17|det_score|LOW_DET_SCORE|Có|—|API giả lập|Có|PASS|
|18|roll|POSE_ROLL|Có|—|API giả lập|Có|PASS|
|19|yaw|POSE_YAW|Có|—|API giả lập|Có|PASS|
|20|pitch|POSE_PITCH|Có|—|API giả lập|Có|PASS|
|21|blur|BLURRY|Có|—|API giả lập|Có|PASS|
|22|brightness|BAD_BRIGHTNESS|Có|—|API giả lập|Có|PASS|
|23|edge|FACE_CROPPED|Có|—|API giả lập|Không|PASS|
|24|min_area|FACE_TOO_SMALL|Có|—|API giả lập|Không|PASS|
|25|max_area|FACE_TOO_CLOSE|Có|—|API giả lập|Không|PASS|
|26|offset|FACE_OFF_CENTER|Có|—|API giả lập|Không|PASS|
|27|light_delta|UNEVEN_LIGHTING|Có|—|API giả lập|Không|PASS|
|28|resolution|LOW_RESOLUTION|Có|—|API giả lập|Không|PASS|
|29|aspect|INVALID_ASPECT_RATIO|Có|—|API giả lập|Không|PASS|
|30|contrast|LOW_CONTRAST|Có|—|API giả lập|Không|PASS|
|31|shadow|UNDEREXPOSED_FACE|Có|—|API giả lập|Không|PASS|
|32|highlight|OVEREXPOSED_FACE|Có|—|API giả lập|Không|PASS|
|33|backlight|BACKLIGHT|Có|—|API giả lập|Không|PASS|
|34|noise|HIGH_NOISE|Có|—|API giả lập|Không|PASS|
|35|blocking|COMPRESSION_ARTIFACTS|Có|—|API giả lập|Không|PASS|
|36|local_shadow|FACE_SHADOW|Có|—|API giả lập|Không|PASS|
|37|color_cast|COLOR_CAST|Có|—|API giả lập|Không|PASS|
|38|focus|OUT_OF_FOCUS|Có|—|API giả lập|Không|PASS|
|39|closed|EYES_CLOSED|Có|MediaPipe|Chạy model|Không|Chưa có nhãn|
|40|wink|ONE_EYE_CLOSED|Có|MediaPipe|Chạy model|Không|Chưa có nhãn|
|41|squint|EYES_SQUINTING|Có|MediaPipe|Chạy model|Không|Chưa có nhãn|
|42|open|MOUTH_OPEN|Có|MediaPipe|Chạy model|Không|Chưa có nhãn|
|43|smile|EXTREME_SMILE|Có|MediaPipe|Chạy model|Không|Chưa có nhãn|
|44|gaze|GAZE_OFF_CAMERA|Có|MediaPipe|Chạy model|Không|Chưa có nhãn|
|45|mask|MASK_DETECTED|Có|AIZOO|Chạy model|Không|Chưa có nhãn|
|46|glasses|SUNGLASSES_DETECTED|Giao diện|Cần ONNX|Chính sách giả lập|Không|Thiếu trọng số|
|47|eyes|EYES_OCCLUDED|Giao diện|Cần ONNX|Chính sách giả lập|Không|Thiếu trọng số|
|48|nose|NOSE_OCCLUDED|Giao diện|Cần ONNX|Chính sách giả lập|Không|Thiếu trọng số|
|49|mouth|MOUTH_OCCLUDED|Giao diện|Cần ONNX|Chính sách giả lập|Không|Thiếu trọng số|
|50|occlusion|FACE_OCCLUDED|Giao diện|Cần ONNX|Chính sách giả lập|Không|Thiếu trọng số|
|51|expression|EXTREME_EXPRESSION|Giao diện|Cần ONNX|Chính sách giả lập|Không|Thiếu trọng số|
|52|makeup|HEAVY_MAKEUP|Giao diện|Cần ONNX|Chính sách giả lập|Không|Thiếu trọng số|
|53|paint|FACE_PAINT|Giao diện|Cần ONNX|Chính sách giả lập|Không|Thiếu trọng số|
|54|spoof|SPOOF_DETECTED|Có|MN3|Chạy model|Không|Chưa có nhãn|
|55|manipulation|FACE_MANIPULATED|Giao diện|Cần ONNX|Chính sách giả lập|Không|Thiếu trọng số|
|56|synthetic|SYNTHETIC_FACE|Giao diện|Cần ONNX|Chính sách giả lập|Không|Thiếu trọng số|
|57|liveness|LIVENESS_FAILED|Giao diện|Cần ONNX|Chính sách giả lập|Không|Thiếu trọng số|
|58|artificial|ARTIFICIAL_FACE|Giao diện|Cần ONNX|Chính sách giả lập|Không|Thiếu trọng số|
|59|prosthetic|PROSTHETIC_DETECTED|Giao diện|Cần ONNX|Chính sách giả lập|Không|Thiếu trọng số|
|60|fiqa|LOW_FACE_QUALITY|Giao diện|Cần ONNX|Chính sách giả lập|Không|Thiếu trọng số|
|61|active|LIVENESS_REQUIRED|Có|—|API giả lập|Không|Yêu cầu thử thách|
|62|forehead_cropped|FOREHEAD_CROPPED|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|63|chin_cropped|CHIN_CROPPED|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|64|face_partially_cropped|FACE_PARTIALLY_CROPPED|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|65|face_distorted|FACE_DISTORTED|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|66|motion_blur|MOTION_BLUR|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|67|pixelated_image|PIXELATED_IMAGE|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|68|glasses_glare|GLASSES_GLARE|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|69|face_glare|FACE_GLARE|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|70|hand_occlusion|HAND_OCCLUSION|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|71|one_eye_occluded|ONE_EYE_OCCLUDED|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|72|partial_occlusion|PARTIAL_OCCLUSION|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|73|tongue_out|TONGUE_OUT|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|74|non_neutral_expression|NON_NEUTRAL_EXPRESSION|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|75|beauty_filter|BEAUTY_FILTER|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|76|excessive_smoothing|EXCESSIVE_SMOOTHING|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|77|face_swap|FACE_SWAP|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|78|deepfake_detected|DEEPFAKE_DETECTED|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|79|print_attack|PRINT_ATTACK|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|80|screen_attack|SCREEN_ATTACK|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|81|replay_attack|REPLAY_ATTACK|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|82|screenshot_detected|SCREENSHOT_DETECTED|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|83|mask_attack|MASK_ATTACK|Chưa|—|Chưa|Không|Chưa hỗ trợ|
|84|mask_3d_attack|MASK_3D_ATTACK|Chưa|—|Chưa|Không|Chưa hỗ trợ|
