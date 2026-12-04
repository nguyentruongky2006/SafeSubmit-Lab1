# SafeSubmit — starter (v0, có lỗi V01–V16)

Đây là baseline **cố ý có lỗ hổng** (đừng triển khai). Làm theo `../labs/`.

```bash
pip install -r requirements.txt pytest hypothesis
python -m pytest -q            # kỳ vọng: 32 pass / 172 fail
```
Windows: xem `../WINDOWS.md` (`..\scripts\setup-windows.ps1`, `..\scripts\test.ps1 -Tree starter`).

Test dùng chung nằm ở `tests/`; `tests/conftest.py` là adapter cho `safesubmit_v0.py`. Khi tách module ở Lab 2, cập nhật adapter. Test tham chiếu `docs/`, `SECURE_CODING.md`, `requirements.txt`, `ssctl.py` ở thư mục gốc cây mã — các tệp này do nhóm tạo dần qua các lab.
