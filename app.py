import streamlit as st
import pandas as pd
import plotly.express as px
import io

# Cấu hình trang web
st.set_page_config(page_title="Hệ thống Tra cứu & Đánh giá KPI", page_icon="🎯", layout="wide")

st.markdown("""
<style>
    .main-header {font-size: 2.2rem; font-weight: 700; color: #1E3A8A; margin-bottom: 0;}
    .sub-header {font-size: 1rem; color: #64748B; margin-bottom: 1.5rem;}
    div[data-testid="stMetric"] {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        padding: 15px;
        border-radius: 10px;
    }
</style>
""", unsafe_allow_html=True)

def load_data():
    df = pd.read_excel("du_lieu_kpi.xlsx")
    # Tự động bỏ các cột trống hoàn toàn (nếu có)
    df = df.dropna(axis=1, how='all')
    # Ép chuẩn tên 7 cột đầu tiên theo đúng thứ tự A -> G
    if len(df.columns) >= 7:
        df = df.iloc[:, :7]
        df.columns = ["Phòng ban", "Công việc", "Mã KPI", "Tên chỉ số KPI", "Đơn vị đo", "Mục tiêu chuẩn", "Trọng số (%)"]
    return df

st.markdown('<p class="main-header">🎯 Hệ Thống Tra Cứu & Đánh Giá Danh Mục KPI</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Chọn phòng ban và nhấp trực tiếp vào vị trí công việc để xem tiêu chuẩn đánh giá</p>', unsafe_allow_html=True)

try:
    df = load_data()

    # Thanh bên (Sidebar) lọc dữ liệu
    with st.sidebar:
        st.header("🔍 Bộ lọc tìm kiếm")
        danh_sach_pb = ["Tất cả phòng ban"] + list(df["Phòng ban"].dropna().unique())
        pb_chon = st.selectbox("Chọn Phòng ban:", danh_sach_pb)
        tu_khoa = st.text_input("Tìm nhanh tên công việc:", placeholder="VD: Sales, Content...")
        st.divider()
        st.caption("💡 **Mẹo sử dụng:** Nhấp đúp vào ô ở cột 'Thực tế đạt được' để thử nghiệm tính điểm KPI tự động.")

    df_loc = df.copy()
    if pb_chon != "Tất cả phòng ban":
        df_loc = df_loc[df_loc["Phòng ban"] == pb_chon]
    if tu_khoa:
        df_loc = df_loc[df_loc["Công việc"].astype(str).str.contains(tu_khoa, case=False, na=False)]

    danh_sach_cv = list(df_loc["Công việc"].dropna().unique())

    if not danh_sach_cv:
        st.warning("Không tìm thấy công việc phù hợp với từ khóa của bạn.")
    else:
        st.subheader("1️⃣ Nhấp chọn vị trí công việc:")
        cv_chon = st.pills(
            "Danh sách công việc",
            options=danh_sach_cv,
            default=danh_sach_cv[0],
            label_visibility="collapsed"
        )

        st.divider()

        if cv_chon:
            ket_qua = df_loc[df_loc["Công việc"] == cv_chon].reset_index(drop=True)
            phong_ban_hien_tai = ket_qua["Phòng ban"].iloc[0]

            st.subheader(f"2️⃣ Chi tiết danh mục KPI: {cv_chon} ({phong_ban_hien_tai})")

            # Chuyển đổi cột số để tránh lỗi tính toán nếu Excel nhập dạng chữ
            ket_qua["Trọng số (%)"] = pd.to_numeric(ket_qua["Trọng số (%)"], errors='coerce').fillna(0)
            ket_qua["Mục tiêu chuẩn"] = pd.to_numeric(ket_qua["Mục tiêu chuẩn"], errors='coerce').fillna(0)

            tong_kpi = len(ket_qua)
            tong_trong_so = ket_qua["Trọng số (%)"].sum()
            trang_thai_ts = "Đạt chuẩn (100%)" if tong_trong_so == 100 else f"Chưa chuẩn ({tong_trong_so}%)"

            m1, m2, m3 = st.columns(3)
            m1.metric("Vị trí công việc", cv_chon)
            m2.metric("Tổng số chỉ số KPI", f"{tong_kpi} chỉ số")
            m3.metric("Tổng trọng số", f"{tong_trong_so}%", delta=trang_thai_ts,
                      delta_color="normal" if tong_trong_so == 100 else "inverse")

            col_table, col_chart = st.columns([1.8, 1])

            with col_table:
                st.markdown("**📋 Bảng tiêu chuẩn & Giả lập tính điểm KPI**")
                bang_hien_thi = ket_qua[["Mã KPI", "Tên chỉ số KPI", "Đơn vị đo", "Mục tiêu chuẩn", "Trọng số (%)"]].copy()
                bang_hien_thi["Thực tế đạt được"] = bang_hien_thi["Mục tiêu chuẩn"]

                bang_chinh_sua = st.data_editor(
                    bang_hien_thi,
                    column_config={
                        "Mã KPI": st.column_config.TextColumn(disabled=True),
                        "Tên chỉ số KPI": st.column_config.TextColumn(disabled=True),
                        "Đơn vị đo": st.column_config.TextColumn(disabled=True),
                        "Mục tiêu chuẩn": st.column_config.NumberColumn(disabled=True),
                        "Trọng số (%)": st.column_config.NumberColumn(disabled=True),
                        "Thực tế đạt được": st.column_config.NumberColumn(
                            help="Nhấp đúp vào ô để nhập kết quả thực tế",
                            min_value=0.0
                        )
                    },
                    use_container_width=True,
                    hide_index=True
                )

                bang_chinh_sua["Tỷ lệ hoàn thành (%)"] = (
                    (bang_chinh_sua["Thực tế đạt được"] / bang_chinh_sua["Mục tiêu chuẩn"].replace(0, 1)) * 100
                ).round(1)
                bang_chinh_sua["Điểm quy đổi (%)"] = (
                    (bang_chinh_sua["Tỷ lệ hoàn thành (%)"] * bang_chinh_sua["Trọng số (%)"]) / 100
                ).round(2)

                tong_diem_kpi = bang_chinh_sua["Điểm quy đổi (%)"].sum().round(1)

                if tong_diem_kpi >= 100:
                    xep_loai = "🏆 Xuất sắc (Loại A)"
                elif tong_diem_kpi >= 85:
                    xep_loai = "✅ Tốt (Loại B)"
                elif tong_diem_kpi >= 70:
                    xep_loai = "⚠️ Đạt yêu cầu (Loại C)"
                else:
                    xep_loai = "❌ Cần cải thiện (Loại D)"

                st.success(f"**Kết quả đánh giá giả lập:** Tổng điểm hoàn thành = **{tong_diem_kpi}%**  |  Xếp loại: **{xep_loai}**")

            with col_chart:
                st.markdown("**📊 Biểu đồ cơ cấu trọng số**")
                fig = px.pie(
                    ket_qua,
                    values="Trọng số (%)",
                    names="Tên chỉ số KPI",
                    hole=0.45,
                    color_discrete_sequence=px.colors.qualitative.Set2
                )
                fig.update_traces(textposition='inside', textinfo='percent+label')
                fig.update_layout(showlegend=False, margin=dict(t=10, b=10, l=10, r=10), height=320)
                st.plotly_chart(fig, use_container_width=True)

            buffer = io.BytesIO()
            with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                bang_chinh_sua.to_excel(writer, index=False, sheet_name='Danh_Gia_KPI')

            st.download_button(
                label="📥 Tải bảng KPI & Kết quả đánh giá (Excel)",
                data=buffer.getvalue(),
                file_name=f"Bao_Cao_KPI_{cv_chon}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary"
            )

except FileNotFoundError:
    st.error("⚠️ Chưa tìm thấy file 'du_lieu_kpi.xlsx'. Hãy đảm bảo file Excel nằm cùng thư mục với 'app.py'!")
except Exception as e:
    st.error(f"Có lỗi xảy ra: {e}")
    st.write("Danh sách tên cột hệ thống đang đọc được từ Excel của bạn:", list(pd.read_excel("du_lieu_kpi.xlsx").columns))
