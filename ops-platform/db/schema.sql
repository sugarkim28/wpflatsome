-- Cơ sở dữ liệu vận hành: khách hàng, nhân viên, công việc, hóa đơn, cảnh báo.
-- Quy mô thiết kế: ~500 khách hàng, ~100 nhân viên, vài trăm nghìn hóa đơn/năm.
-- NocoDB đọc trực tiếp các bảng này làm giao diện cho nhân viên.

CREATE TABLE IF NOT EXISTS phong_ban (
    id          SERIAL PRIMARY KEY,
    ten         TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS nhan_vien (
    id          SERIAL PRIMARY KEY,
    ma_nv       TEXT NOT NULL UNIQUE,
    ho_ten      TEXT NOT NULL,
    email       TEXT UNIQUE,
    dien_thoai  TEXT,
    phong_ban_id INT REFERENCES phong_ban(id),
    vai_tro     TEXT NOT NULL DEFAULT 'ke_toan'
                CHECK (vai_tro IN ('ke_toan','truong_nhom','sale','quan_ly','admin')),
    truong_nhom_id INT REFERENCES nhan_vien(id),
    dang_lam    BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS khach_hang (
    id              SERIAL PRIMARY KEY,
    mst             TEXT NOT NULL UNIQUE CHECK (mst ~ '^[0-9]{10}(-[0-9]{3})?$'),
    ten             TEXT NOT NULL,
    dia_chi         TEXT,
    nguoi_lien_he   TEXT,
    email_lien_he   TEXT,
    zalo            TEXT,
    -- Cấu hình kê khai
    ky_ke_khai_gtgt TEXT NOT NULL DEFAULT 'quy' CHECK (ky_ke_khai_gtgt IN ('thang','quy','khong')),
    ky_ke_khai_tncn TEXT NOT NULL DEFAULT 'quy' CHECK (ky_ke_khai_tncn IN ('thang','quy','khong')),
    co_bhxh         BOOLEAN NOT NULL DEFAULT FALSE,
    thang_ket_thuc_nam_tc INT NOT NULL DEFAULT 12 CHECK (thang_ket_thuc_nam_tc BETWEEN 1 AND 12),
    -- Dịch vụ
    goi_dich_vu     TEXT,
    ngay_bat_dau    DATE,
    trang_thai      TEXT NOT NULL DEFAULT 'dang_phuc_vu'
                    CHECK (trang_thai IN ('dang_phuc_vu','tam_dung','da_ngung')),
    co_uy_quyen     BOOLEAN NOT NULL DEFAULT FALSE,  -- đã có giấy ủy quyền tra cứu/tải dữ liệu
    -- Tên mục trong kho mật khẩu (Vaultwarden). KHÔNG lưu mật khẩu ở đây.
    vault_item_hddt     TEXT,
    vault_item_thue     TEXT,
    vault_item_bhxh     TEXT,
    ma_smartpro     TEXT,   -- mã dữ liệu/công ty tương ứng trong SmartPro
    ghi_chu         TEXT
);

-- Phân công: 1 khách có thể có kế toán chính + kế toán phụ/kiểm soát
CREATE TABLE IF NOT EXISTS phan_cong (
    khach_hang_id   INT NOT NULL REFERENCES khach_hang(id) ON DELETE CASCADE,
    nhan_vien_id    INT NOT NULL REFERENCES nhan_vien(id),
    vai_tro         TEXT NOT NULL DEFAULT 'chinh' CHECK (vai_tro IN ('chinh','phu','kiem_soat')),
    tu_ngay         DATE NOT NULL DEFAULT CURRENT_DATE,
    den_ngay        DATE,
    PRIMARY KEY (khach_hang_id, nhan_vien_id, vai_tro, tu_ngay)
);

CREATE TABLE IF NOT EXISTS cong_viec (
    id              SERIAL PRIMARY KEY,
    khach_hang_id   INT REFERENCES khach_hang(id) ON DELETE CASCADE,
    nhan_vien_id    INT REFERENCES nhan_vien(id),
    loai            TEXT NOT NULL,          -- vd: TK_GTGT, TK_TNCN, TAM_NOP_TNDN, BCTC, QT_TNDN, QT_TNCN, BHXH, TAI_HOA_DON, KHAC
    ky              TEXT NOT NULL,          -- vd: 2026-11, 2026-Q4, 2026
    tieu_de         TEXT NOT NULL,
    han_chot        DATE NOT NULL,
    trang_thai      TEXT NOT NULL DEFAULT 'moi'
                    CHECK (trang_thai IN ('moi','dang_lam','cho_khach','cho_duyet','hoan_thanh','huy')),
    nguon           TEXT NOT NULL DEFAULT 'lich_thue',  -- lich_thue | thong_bao_cqt | thu_cong | bot
    ghi_chu         TEXT,
    tao_luc         TIMESTAMPTZ NOT NULL DEFAULT now(),
    hoan_thanh_luc  TIMESTAMPTZ,
    UNIQUE (khach_hang_id, loai, ky)        -- chạy lại bộ sinh lịch không tạo trùng
);
CREATE INDEX IF NOT EXISTS ix_cong_viec_han ON cong_viec (trang_thai, han_chot);
CREATE INDEX IF NOT EXISTS ix_cong_viec_nv ON cong_viec (nhan_vien_id, trang_thai);

CREATE TABLE IF NOT EXISTS hoa_don (
    id              BIGSERIAL PRIMARY KEY,
    khach_hang_id   INT NOT NULL REFERENCES khach_hang(id) ON DELETE CASCADE,
    chieu           TEXT NOT NULL CHECK (chieu IN ('mua_vao','ban_ra')),
    mau_so          TEXT,           -- KHMSHDon
    ky_hieu         TEXT,           -- KHHDon
    so_hd           TEXT NOT NULL,  -- SHDon
    ngay_lap        DATE,
    mst_ban         TEXT,
    ten_ban         TEXT,
    mst_mua         TEXT,
    ten_mua         TEXT,
    hinh_thuc_tt    TEXT,
    tien_truoc_thue NUMERIC(18,2),
    tien_thue       NUMERIC(18,2),
    tong_tien       NUMERIC(18,2),
    ma_cqt          TEXT,
    nguon           TEXT NOT NULL DEFAULT 'tinhoc119', -- tinhoc119 | hddt_bot | thu_cong
    duong_dan_file  TEXT,
    nap_luc         TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (khach_hang_id, chieu, mst_ban, mau_so, ky_hieu, so_hd)
);
CREATE INDEX IF NOT EXISTS ix_hoa_don_kh_ngay ON hoa_don (khach_hang_id, ngay_lap);

CREATE TABLE IF NOT EXISTS canh_bao (
    id              BIGSERIAL PRIMARY KEY,
    khach_hang_id   INT REFERENCES khach_hang(id) ON DELETE CASCADE,
    hoa_don_id      BIGINT REFERENCES hoa_don(id) ON DELETE CASCADE,
    ma_quy_tac      TEXT NOT NULL,
    muc_do          TEXT NOT NULL CHECK (muc_do IN ('thap','trung_binh','cao')),
    noi_dung        TEXT NOT NULL,
    trang_thai      TEXT NOT NULL DEFAULT 'mo' CHECK (trang_thai IN ('mo','da_xu_ly','bo_qua')),
    tao_luc         TIMESTAMPTZ NOT NULL DEFAULT now()
);
-- Nhập lại cùng hóa đơn không sinh trùng cảnh báo
CREATE UNIQUE INDEX IF NOT EXISTS ux_canh_bao_hd ON canh_bao (hoa_don_id, ma_quy_tac) WHERE hoa_don_id IS NOT NULL;

-- Nhật ký mỗi lượt chạy bot/nhập liệu: màn hình "Việc cần xử lý" đọc bảng này
CREATE TABLE IF NOT EXISTS lan_chay (
    id              BIGSERIAL PRIMARY KEY,
    tac_vu          TEXT NOT NULL,      -- sinh_lich | nhap_hoa_don | ai_review | xuat_smartpro | bot_*
    khach_hang_id   INT REFERENCES khach_hang(id),
    bat_dau         TIMESTAMPTZ NOT NULL DEFAULT now(),
    ket_thuc        TIMESTAMPTZ,
    trang_thai      TEXT NOT NULL DEFAULT 'dang_chay'
                    CHECK (trang_thai IN ('dang_chay','thanh_cong','thieu_du_lieu','loi_dang_nhap','loi_cong','can_nguoi_xu_ly','loi')),
    so_ban_ghi      INT DEFAULT 0,
    thong_diep      TEXT,
    anh_loi         TEXT
);

-- Báo cáo nhanh cho trưởng nhóm: tải công việc theo nhân viên
CREATE OR REPLACE VIEW v_tai_cong_viec AS
SELECT nv.id AS nhan_vien_id, nv.ho_ten,
       (SELECT COUNT(DISTINCT pc.khach_hang_id) FROM phan_cong pc
         WHERE pc.nhan_vien_id = nv.id AND pc.den_ngay IS NULL) AS so_khach,
       COUNT(cv.id) AS viec_dang_mo,
       COUNT(cv.id) FILTER (WHERE cv.han_chot < CURRENT_DATE) AS viec_tre_han,
       COUNT(cv.id) FILTER (WHERE cv.han_chot BETWEEN CURRENT_DATE AND CURRENT_DATE + 5) AS viec_sap_den_han
FROM nhan_vien nv
LEFT JOIN cong_viec cv ON cv.nhan_vien_id = nv.id AND cv.trang_thai NOT IN ('hoan_thanh','huy')
WHERE nv.dang_lam
GROUP BY nv.id, nv.ho_ten;
