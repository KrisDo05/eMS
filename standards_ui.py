"""Read-only folder standard browser, driven by the project creation schema."""
from theme import themed_style, themed_color


import unicodedata

from PySide6.QtCore import QEvent, Qt, QSize, QTimer
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication, QAbstractItemView, QComboBox, QFrame, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QPushButton, QSplitter, QTableWidget,
    QTableWidgetItem, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget, QSizePolicy,
    QTabWidget, QScrollArea,
)

from project_core import profile_tree, GUIDE_PROFILE, LEGACY_PROFILE, GUIDE_SITE, LEGACY_SITE, site_subfolders, SITE_FEEDBACK, FEEDBACK_SUBFOLDERS
from master_templates import SPECS
from folder_standard import release_subfolders, FLUID_PARENT, FLUID_SYSTEMS
from folder_guidance import guidance_for
from i18n import language, tr
import re

# Display metadata only. Actual names and numbering always come from project_core.
SECTION_DETAILS = {
    "00. COM": ("Thông tin & quản lý chung", "Quản lý hồ sơ dự án, kế hoạch, cuộc họp, rủi ro và báo cáo."),
    "01. CUSTOMER": ("Tài liệu khách hàng", "Tập hợp yêu cầu, tiêu chuẩn, khảo sát và trao đổi với khách hàng."),
    "02. SALES": ("Hồ sơ kinh doanh", "Lưu báo giá, hợp đồng và hồ sơ chuyển giao dự án."),
    "03. SOL": ("Giải pháp kỹ thuật", "Phân tích khả thi, concept, năng lực và dự toán thiết bị."),
    "04. SIM": ("Mô phỏng", "Lưu layout, tài nguyên, mô hình và kết quả mô phỏng."),
    "05. MECH": ("Thiết kế cơ khí", "Quản lý đầu vào, bản vẽ 3D/2D, BOM và hồ sơ phát hành cơ khí."),
    "06. ELEC": ("Thiết kế điện", "Quản lý đầu vào, EPLAN, danh sách I/O, BOM và bản phát hành điện."),
    "07. SW": ("Lập trình & điều khiển", "Quản lý chương trình PLC, HMI, robot, SCADA, vision, AGV/AMR và backup."),
    "08. SUP": ("Mua hàng & giao nhận", "Quản lý hồ sơ mua sắm và giao nhận vật tư, thiết bị."),
    "09. FAT": ("Kiểm tra tại xưởng", "Quản lý checklist, kết quả kiểm tra và punch list trước khi giao hàng."),
    "10. SITE": ("Lắp đặt & chạy thử", "Quản lý lắp đặt, kiểm tra I/O, chức năng, trial, đào tạo, SAT và báo cáo site."),
    "11. SERVICE": ("Dịch vụ & bảo trì", "Lưu hồ sơ bảo trì, yêu cầu thay đổi và bản sao lưu sau bàn giao."),
}

FOLDER_DETAILS = {
    "Project Info": "Thông tin dự án: mã dự án, tên, khách hàng, factory, plant và người phụ trách. eMS tự tạo Excel và metadata khi tạo dự án.",
    "Planning": "Kế hoạch tổng thể, mốc tiến độ và lịch triển khai.",
    "Meeting Records": "Biên bản họp, công việc cần thực hiện, người phụ trách và hạn hoàn thành.",
    "Risk and Change": "Rủi ro, vấn đề phát sinh, yêu cầu thay đổi và kết quả xử lý.",
    "Reports": "Báo cáo tổng hợp hoặc báo cáo kỹ thuật theo giai đoạn.",
    "URS": "Yêu cầu người dùng, thông số và tiêu chí nghiệm thu từ khách hàng.",
    "Standards": "Tiêu chuẩn kỹ thuật và quy định áp dụng cho dự án.",
    "Site Survey": "Dữ liệu khảo sát hiện trường, hình ảnh và điều kiện lắp đặt.",
    "Reference": "Các tài liệu và bản vẽ tham khảo.",
    "Communication": "Trao đổi kỹ thuật và xác nhận với khách hàng.",
    "Quotation": "Báo giá, phạm vi công việc và các phương án thương mại.",
    "Contract": "Hợp đồng và các phụ lục có liên quan.",
    "Handover": "Hồ sơ chuyển giao từ kinh doanh sang triển khai.",
    "Feasibility": "Đánh giá tính khả thi và các ràng buộc kỹ thuật.",
    "Concept": "Phương án giải pháp và thiết kế sơ bộ.",
    "Capacity": "Tính toán năng lực, cycle time và hiệu suất dự kiến.",
    "Preliminary BOM": "Danh mục vật tư, thiết bị và số lượng sơ bộ.",
    "Layout": "Bố trí tổng thể và vị trí thiết bị.",
    "Resources": "Model, thư viện và dữ liệu đầu vào phục vụ mô phỏng.",
    "Simulation": "Project mô phỏng, chương trình và kết quả kiểm tra.",
    "Input": "Tài liệu đầu vào và yêu cầu kỹ thuật đã được xác nhận.",
    "3D Design": "Model 3D, assembly và dữ liệu thiết kế cơ khí.",
    "2D Drawings": "Bản vẽ chế tạo, lắp ráp và các chi tiết kỹ thuật.",
    "BOM": "Danh mục vật tư, thiết bị, mã hàng và số lượng.",
    "Release": "Hồ sơ thiết kế đã kiểm tra và phát hành.",
    "EPLAN": "Project EPLAN, sơ đồ điện và tài liệu thiết kế.",
    "IO List": "Danh sách tín hiệu PLC, robot và thiết bị ngoại vi.",
    "PLC": "Chương trình PLC, block, cấu hình mạng và dữ liệu liên quan.",
    "HMI": "Project HMI, giao diện vận hành và cấu hình.",
    "Robot": "Chương trình robot, tool, work object và cấu hình controller.",
    "SCADA": "Project SCADA, tag, alarm và dữ liệu giám sát.",
    "Vision": "Cấu hình và chương trình hệ thống thị giác máy.",
    "AGV AMR": "Chương trình, giao tiếp và cấu hình hệ thống AGV/AMR.",
    "Backup": "Bản sao lưu có ngày, phiên bản và thông tin thiết bị.",
    "Purchasing": "Yêu cầu mua hàng, đơn hàng và tài liệu theo dõi vật tư.",
    "Delivery": "Packing list, giao nhận và chứng từ vận chuyển.",
    "Checklist": "Danh sách kiểm tra và tiêu chí xác nhận trước khi giao hàng.",
    "Test Records": "Biên bản kiểm tra, giá trị đo và kết quả thử nghiệm.",
    "Punch List": "Danh sách tồn tại, người phụ trách và trạng thái khắc phục.",
    "Installation": "Hồ sơ lắp đặt thiết bị, cơ khí, điện và kiểm tra hiện trường.",
    "IO Check": "Kết quả kiểm tra I/O và xác nhận từng tín hiệu.",
    "Function Test": "Biên bản kiểm tra chức năng và điều kiện vận hành.",
    "Trial": "Kết quả chạy thử, cycle time, lỗi phát sinh và cải tiến.",
    "Training": "Tài liệu đào tạo và xác nhận hướng dẫn vận hành.",
    "SAT": "Hồ sơ nghiệm thu tại nhà máy và kết quả kiểm tra.",
    "Site Management": "Kế hoạch site, báo cáo theo ngày và theo dõi các vấn đề tồn tại.",
    "Site Planning": "Lịch làm việc tại site, nhân sự và công việc dự kiến.",
    "Daily Report": "Một báo cáo Excel tổng hợp cho mỗi ngày triển khai, liên kết với hồ sơ kỹ thuật.",
    "Maintenance": "Lịch bảo trì, công việc thực hiện và kết quả kiểm tra.",
    "Change Requests": "Yêu cầu thay đổi sau bàn giao và hồ sơ xác nhận.",
}


# Folder names remain canonical; only visible descriptions are localized.
GUIDE_DETAILS = {
    "00_COM": ("General & project management", "Thông tin & quản lý chung", "Project information, planning, document register, meetings and changes.", "Thông tin dự án, tiến độ, quản lý tài liệu, cuộc họp và thay đổi."),
    "01_Customer": ("Customer documents", "Tài liệu khách hàng", "Requirements, standards, process and site inputs.", "Yêu cầu, tiêu chuẩn, dữ liệu sản phẩm, quy trình và hiện trường."),
    "02_SALES": ("Sales", "Hồ sơ kinh doanh", "Tender, proposals, contract and handover.", "Hồ sơ chào thầu, báo giá, hợp đồng và chuyển giao."),
    "03_SOL": ("Technical solution", "Giải pháp kỹ thuật", "Feasibility, concept, capacity and system architecture.", "Tính khả thi, concept, năng lực và kiến trúc hệ thống."),
    "04_PUR": ("Procurement", "Mua hàng", "Supplier quotations, evaluation, orders and deliveries.", "Báo giá, đánh giá nhà cung cấp, đơn hàng và giao nhận."),
    "05_SIM": ("Simulation", "Mô phỏng & chu kỳ", "Input models, software environments and cycle-time validation.", "Model đầu vào, môi trường phần mềm và đánh giá cycle time."),
    "06_LAYOUT": ("Layout", "Bố trí tổng thể", "Inputs, 2D/3D layout and issued packages.", "Đầu vào, layout 2D/3D và hồ sơ phát hành."),
    "07_MEC": ("Mechanical design", "Thiết kế cơ khí", "Design inputs, concept, calculations, 3D/2D, fluid power, BOM and release.", "Đầu vào, concept, tính toán, 3D/2D, truyền động lưu chất, BOM và phát hành."),
    "08_ELE": ("Electrical design", "Thiết kế điện", "Inputs, concept, calculation, design, I/O, network, safety, cables, BOM and release.", "Đầu vào, concept, tính toán, thiết kế, I/O–network, safety, cable, BOM và phát hành."),
    "09_PROG": ("Programming", "Lập trình", "PLC, HMI, robot, SCADA, vision, AGV/AMR, integration and release.", "PLC, HMI, robot, SCADA, vision, AGV/AMR, tích hợp và phát hành."),
    "10_WKS": ("Workshop", "Xưởng & kiểm tra", "Fabrication, panel build, FAT, punch list and shipment.", "Chế tạo, lắp tủ, FAT, punch list và xuất hàng."),
    "11_SITE": ("Site & commissioning", "Lắp đặt & chạy thử", "Installation, I/O, commissioning, SAT, trial and daily reports.", "Lắp đặt, kiểm tra I/O, chạy thử, SAT, trial và báo cáo ngày."),
    "12_Service": ("Service", "Dịch vụ & bảo trì", "Warranty, repairs, maintenance and modifications.", "Bảo hành, sửa chữa, bảo trì và nâng cấp."),
    "99_Archive": ("Archive", "Lưu trữ", "Keep final or superseded records separately from active work.", "Lưu hồ sơ cuối cùng hoặc đã thay thế, tách khỏi bản đang làm."),
}

GUIDE_CHILDREN = {
    "Project_Info": "Thông tin dự án: mã, tên khách hàng, factory, plant và người phụ trách.",
    "Master_Timeline": "Kế hoạch tổng thể, milestone, người phụ trách và tiến độ.",
    "Document_Register": "Danh mục tài liệu, revision, trạng thái phát hành và người phê duyệt.",
    "Meetings_And_Actions": "Biên bản họp, quyết định và công việc cần thực hiện.",
    "Issues_And_Changes": "Vấn đề phát sinh, yêu cầu thay đổi và theo dõi xử lý.",
    "Customer_Requirements": "URS, yêu cầu kỹ thuật và tiêu chí nghiệm thu.",
    "Customer_Standards": "Tiêu chuẩn và quy định kỹ thuật của khách hàng.",
    "Product_And_Process_Data": "Thông số sản phẩm, quy trình, SKU và năng suất.",
    "Site_Information": "Dữ liệu khảo sát, mặt bằng và điều kiện hiện trường.",
    "RFQ_And_Tender": "Hồ sơ yêu cầu báo giá và chào thầu.",
    "Quotation_And_Proposal": "Báo giá, đề xuất kỹ thuật và phạm vi công việc.",
    "Negotiation_And_Contract": "Thương thảo, hợp đồng và phụ lục.",
    "Project_Handover": "Hồ sơ chuyển giao từ kinh doanh sang triển khai.",
    "Feasibility_Study": "Đánh giá tính khả thi và ràng buộc kỹ thuật.",
    "Concept_And_Process_Flow": "Concept giải pháp và lưu đồ quy trình.",
    "Capacity_And_Cycle_Time": "Tính toán năng lực, công suất và cycle time.",
    "System_Architecture": "Kiến trúc hệ thống, thiết bị và giao tiếp.",
    "Technical_Solution": "Phương án kỹ thuật được chọn và tài liệu xác nhận.",
    "Supplier_RFQ": "Yêu cầu báo giá gửi nhà cung cấp.",
    "Supplier_Evaluation": "So sánh và đánh giá nhà cung cấp.",
    "Purchase_Request_And_Order": "Yêu cầu mua hàng, đơn hàng và phê duyệt.",
    "Supplier_Documents": "Catalogue, chứng chỉ và tài liệu nhà cung cấp.",
    "Delivery_Tracking": "Theo dõi tiến độ giao vật tư, thiết bị.",
    "Input_Models": "Model và dữ liệu đầu vào cho mô phỏng.",
    "Cycle_Time_Validation": "Kiểm tra và xác nhận cycle time dự kiến.",
    "Simulation_Reports": "Báo cáo kết quả mô phỏng và các vấn đề cần xử lý.",
    "Site_And_Reference_Layout": "Layout tham chiếu và dữ liệu khảo sát site.",
    "Master_2D_Layout": "Layout 2D tổng thể, vị trí và kích thước thiết bị.",
    "Master_3D_Layout": "Model 3D tổng thể hệ thống.",
    "Equipment_Positioning": "Định vị thiết bị, tọa độ và khoảng cách.",
    "Layout_Approval": "Bản vẽ layout phát hành và xác nhận phê duyệt.",
    "Mechanical_Concept": "Phương án và nguyên lý thiết kế cơ khí.",
    "3D_Design": "Model 3D, assembly và thiết kế chi tiết.",
    "Jig_And_Tooling": "Thiết kế đồ gá, tool và cơ cấu chuyên dụng.",
    "Manufacturing_And_Assembly_Drawings": "Bản vẽ chế tạo, lắp ráp và chi tiết kỹ thuật.",
    "Pneumatic_Design": "Sơ đồ khí nén, tính toán và danh mục thiết bị.",
    "Mechanical_BOM": "BOM cơ khí: mã hàng, vật tư và số lượng.",
    "Electrical_Architecture_And_Calculation": "Kiến trúc điện, tính toán tải và chọn thiết bị.",
    "Electrical_Schematics_And_Panel": "Sơ đồ điện, project EPLAN và bố trí tủ.",
    "IO_Devices_And_Network": "Danh sách I/O, thiết bị hiện trường và mạng truyền thông.",
    "Machine_Safety": "Hồ sơ thiết kế và kiểm tra an toàn máy.",
    "Cable_And_Wiring": "Danh sách cáp, sơ đồ đấu nối và tuyến dây.",
    "Electrical_BOM": "BOM điện: mã thiết bị, thông số và số lượng.",
    "System_Sequence_And_Interface": "Trình tự hệ thống, interface và I/O mapping.",
    "Internal_Integration_Test": "Kết quả kiểm tra tích hợp nội bộ.",
    "Fabrication_And_Assembly": "Hồ sơ chế tạo và lắp ráp cơ khí.",
    "Panel_Build_And_Wiring": "Hồ sơ lắp tủ điện và đấu dây tại xưởng.",
    "Pre_FAT": "Checklist chuẩn bị và kiểm tra trước FAT.",
    "FAT": "Biên bản Factory Acceptance Test.",
    "Punch_List_And_Retest": "Danh sách tồn tại, khắc phục và kiểm tra lại.",
    "Packing_And_Shipment": "Packing list và hồ sơ xuất hàng.",
    "Site_Readiness": "Điều kiện sẵn sàng trước khi triển khai tại site.",
    "Installation_And_Assembly": "Hồ sơ lắp đặt, lắp ráp thiết bị tại site.",
    "Wiring_And_IO_Check": "Kiểm tra đấu dây, I/O và kết quả xác nhận.",
    "Commissioning": "Kiểm tra chức năng và chạy thử hệ thống.",
    "Adjustment_And_Optimization": "Tinh chỉnh, tối ưu và xác nhận kết quả.",
    "SAT": "Biên bản Site Acceptance Test.",
    "Production_Trial": "Kết quả chạy thử với sản phẩm và dữ liệu năng suất.",
    "Training_And_Handover": "Hướng dẫn vận hành, đào tạo và bàn giao.",
    "Project_Closing": "Hồ sơ đóng dự án và các hạng mục hoàn thành.",
    "Site_Management": "Kế hoạch site, báo cáo theo ngày và theo dõi vấn đề tồn tại.",
    "Service_Handover": "Hồ sơ chuyển giao cho bộ phận dịch vụ.",
    "Warranty_And_Support": "Bảo hành, hỗ trợ và trao đổi kỹ thuật.",
    "Fault_And_Repair_History": "Lịch sử lỗi, phân tích và sửa chữa.",
    "Preventive_Maintenance": "Lịch và hồ sơ bảo trì phòng ngừa.",
    "Modifications_And_Updates": "Thay đổi, nâng cấp và bản phát hành sau bàn giao.",
}

def bi(en, vi):
    return vi if language() == "vi" else en

def template_names(profile, path):
    names = [name + ".xlsx" for name, guide, legacy, *_ in SPECS
             if path == (guide if profile == GUIDE_PROFILE else legacy)]
    meeting = "00_COM/00.03_Meetings_And_Actions" if profile == GUIDE_PROFILE else "00. COM/00.02. Meeting Records"
    if profile == GUIDE_PROFILE and path == GUIDE_SITE + "/" + SITE_FEEDBACK:
        names.append("Site_Feedback_Register.xlsx")
    if path == meeting:
        names.append("Meeting_Minutes.docx")
    info = "00_COM/00.00_Project_Info" if profile == GUIDE_PROFILE else "00. COM/00.00. Project Info"
    if path == info:
        names.insert(0, "[ProjectCode]_Project_Info.xlsx")
    return names

ROLE = Qt.ItemDataRole.UserRole
PAGE_STYLE = """
QWidget#standardsPage { background: #F2F0ED; }
QWidget#standardsPage QLabel { background: transparent; }
QLabel#standardTitle { font-size: 26px; font-weight: 700; color: #292D31; }
QLabel#standardSubtitle { color: #666B70; font-size: 13px; }
QComboBox#standardProfile { background: #FFFFFF; border: 1px solid #D5D1CC; border-radius: 7px; padding: 8px 12px; color: #A64B0A; }
QLabel#standardTag { background: #FAE6D6; border: 1px solid #D6A479;
    border-radius: 8px; color: #A64B0A; padding: 7px 12px; font-weight: 600; }
QFrame#standardCard { background: #FFFFFF; border: 1px solid #D5D1CC; border-radius: 12px; }
QFrame#standardBar { background: #EAE7E3; border-top-left-radius: 11px; border-top-right-radius: 11px; }
QFrame#standardBar QLabel { color: #292D31; font-size: 15px; font-weight: 600; }
QFrame#standardBar QPushButton { background: #FFFFFF; border: 1px solid #D6A479;
    color: #292D31; padding: 6px 10px; border-radius: 6px; font-size: 12px; }
QFrame#standardBar QPushButton:hover { background: #FAE6D6; }
QLabel#standardSection { font-weight: 700; font-size: 15px; color: #292D31; }
QLabel#folderName { font-size: 19px; font-weight: 700; color: #292D31; }
QLabel#folderPurpose { font-size: 14px; color: #292D31; }
QLabel#standardPath { font-size: 12px; color: #666B70; }
QLabel#standardHint { font-size: 12px; color: #666B70; }
QLabel#standardRule { font-size: 13px; color: #666B70; }
QFrame#standardNotes { background: #F8F7F5; border: 1px solid #D5D1CC; border-radius: 10px; }
QPushButton#standardAction { color: #A64B0A; background: #F8F7F5; border: 1px solid #D5D1CC;
    border-radius: 6px; padding: 7px 10px; font-size: 12px; }
QPushButton#standardAction:hover { background: #FAE6D6; }
QLineEdit#standardSearch { border: 1px solid #D5D1CC; border-radius: 7px; padding: 8px 10px;
    background: #FFFFFF; }
QLineEdit#standardSearch:focus { border: 1px solid #E67E22; background: #FFFFFF; }
QTreeWidget#standardTree { border: 0; background: #FFFFFF; alternate-background-color: #F8F7F5;
    outline: 0; font-size: 14px; }
QTreeWidget#standardTree::item { height: 26px; padding: 2px 4px; border-radius: 4px; }
QTreeWidget#standardTree::item:hover { background: #FAE6D6; }
QTreeWidget#standardTree::item:selected { background: #FAE6D6; color: #292D31; }
QTableWidget#standardTable { background: #FFFFFF; alternate-background-color: #F8F7F5;
    border: 1px solid #D5D1CC; gridline-color: #D5D1CC; font-size: 13px; }
QTableWidget#standardTable QHeaderView::section { background: #EAE7E3; color: #666B70;
    border: 0; border-bottom: 1px solid #D5D1CC; padding: 9px 8px; font-weight: 600; }
QTableWidget#standardTable::item { padding: 0; }
QLabel#tableText { font-size: 13px; color: #292D31; }
QTabWidget#guideTabs::pane { border: 0; border-top: 1px solid #D5D1CC; background: #FFFFFF; }
QTabWidget#guideTabs QTabBar::tab { background: #F2F0ED; color: #666B70;
    padding: 10px 16px; margin-right: 4px; border: 1px solid #D5D1CC;
    border-top-left-radius: 7px; border-top-right-radius: 7px; font-weight: 600; }
QTabWidget#guideTabs QTabBar::tab:selected { background: #FAE6D6; color: #292D31;
    border-bottom: 2px solid #E67E22; }
QScrollArea#guideScroll { border: 0; background: #FFFFFF; }
QWidget#guideBody { background: #FFFFFF; }
QWidget#guideBody > QWidget { background: transparent; }
QLabel#guideHeading { color: #A64B0A; font-size: 14px; font-weight: 700; }
QLabel#guideText { color: #292D31; font-size: 14px; }
QWidget#guideBody QLabel#guideExample { background: #F8F7F5; border: 1px solid #D5D1CC;
    border-radius: 6px; padding: 9px; color: #666B70; font-family: Consolas, monospace; font-size: 13px; }
QFrame#guideDivider { background: #D5D1CC; max-height: 1px; }
QSplitter::handle { background: transparent; }
"""


def plain(text="", object_name="", wrap=False):
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    if object_name:
        label.setObjectName(object_name)
    label.setWordWrap(wrap)
    return label


def folder_icon(size=20, opened=False):
    """Small platform-independent folder icon, rendered at high DPI."""
    pixmap = QPixmap(size * 2, size * 2)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(size / 24, size / 24)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#E3A73A"))
    painter.drawRoundedRect(2, 4, 10, 8, 2, 2)
    painter.drawRoundedRect(2, 7, 20, 14, 2, 2)
    painter.setPen(QPen(QColor("#E6AA3A"), 0.7))
    painter.setBrush(QColor("#FFE09B" if opened else "#FFD477"))
    painter.drawRoundedRect(2, 9, 20, 12, 2, 2)
    painter.end()
    return QIcon(pixmap)


def folder_nodes(profile=GUIDE_PROFILE):
    """Build a preview from the actual folder-creation profile, not a second schema."""
    for section, children in profile_tree(profile).items():
        if section in GUIDE_DETAILS:
            en_title, vi_title, en_desc, vi_desc = GUIDE_DETAILS[section]
            title, description = bi(en_title, vi_title), bi(en_desc, vi_desc)
        else:
            vi_title, vi_desc = SECTION_DETAILS.get(section, (section, "Hồ sơ của nhóm dự án này."))
            title = bi(section.split(". ", 1)[-1], vi_title)
            description = bi("Project records for " + title + ".", vi_desc)
        node = {"name": section, "title": title, "description": description, "children": []}
        entries = list(children)
        if section == "11_SITE":
            entries.append(GUIDE_SITE.split("/")[-1])
        if section == "05_SIM":
            entries.insert(1, "05.01_<selected software>")
        for child in entries:
            key = re.sub(r"^\d+\.\d+(?:[._ ]+)", "", child)
            human = key.replace("_", " ")
            vi_desc = GUIDE_CHILDREN.get(key, FOLDER_DETAILS.get(human, "Lưu trữ hồ sơ " + human + "."))
            virtual = child == "05.01_<selected software>"
            if virtual:
                human = bi("Selected simulation software", "Phần mềm mô phỏng đã chọn")
                desc = bi("Created only when a software template is selected from the Software Library.", "Chỉ tạo khi chọn mẫu phần mềm từ Thư viện phần mềm.")
                child = bi(child, "05.01_<phần mềm đã chọn>")
            elif section == "06_LAYOUT":
                guide = guidance_for(("PROJECT_ROOT", section, child), language())
                human = guide.title
                desc = bi({
                    "Input": "Survey, site plans and reference models.",
                    "2D": "2D plans, dimensions and positioning data.",
                    "3D": "Master 3D models, coordinates and coordination review.",
                    "Release": "Issued, approved and as-built layout packages.",
                }[key], {
                    "Input": "Khảo sát, mặt bằng hiện trạng và model tham chiếu.",
                    "2D": "Bản vẽ 2D, kích thước và tọa độ định vị.",
                    "3D": "Model 3D tổng thể, tọa độ và kiểm tra phối hợp.",
                    "Release": "Layout phát hành, phê duyệt và as-built.",
                }[key])
            elif section == "07_MEC":
                guide = guidance_for(("PROJECT_ROOT", section, child), language())
                human = guide.title
                desc = bi({
                    "Input": "Requirements, interfaces and design references.",
                    "Concept": "Mechanism principles and concept review.",
                    "Calculation": "Sizing, calculations and engineering verification.",
                    "3D": "Native parts and detailed assemblies, including tooling.",
                    "2D": "Manufacturing and assembly drawings, including tooling.",
                    "Fluid_Power": "Optional pneumatic, hydraulic and vacuum systems.",
                    "BOM": "Mechanical bill of materials.",
                    "Release": "Issued, checked and final as-built mechanical packages.",
                }[key], {
                    "Input": "Yêu cầu, giao diện và dữ liệu đầu vào thiết kế.",
                    "Concept": "Nguyên lý cơ cấu và review phương án.",
                    "Calculation": "Tính toán, tính chọn và kiểm chứng cơ khí.",
                    "3D": "Model part và assembly chi tiết, gồm đồ gá/tool.",
                    "2D": "Bản vẽ chế tạo, lắp ráp và đồ gá/tool.",
                    "Fluid_Power": "Hệ khí nén, thủy lực và chân không (tùy chọn).",
                    "BOM": "Danh mục vật tư cơ khí.",
                    "Release": "Hồ sơ cơ khí đã phát hành và as-built.",
                }[key])
            elif section == "08_ELE":
                guide = guidance_for(("PROJECT_ROOT", section, child), language())
                human = guide.title
                desc = bi({
                    "Input": "Requirements, supply data and design references.",
                    "Concept": "Power and control architecture.",
                    "Calculation": "Load, power supply, cable, protection and panel sizing.",
                    "Design": "Native electrical schematics and 2D/3D panel layout.",
                    "IO_Network": "Physical I/O, device tags, network topology and addresses.",
                    "Safety": "Safety functions, zones and design assessment records.",
                    "Cable": "Cable list, from-to, terminal and wiring schedules.",
                    "BOM": "Electrical bill of materials.",
                    "Release": "Issued and as-built electrical packages.",
                }[key], {
                    "Input": "Yêu cầu, nguồn cấp và dữ liệu tham chiếu.",
                    "Concept": "Kiến trúc cấp nguồn và điều khiển.",
                    "Calculation": "Tính toán tải, nguồn, cáp, bảo vệ và tủ.",
                    "Design": "Sơ đồ điện gốc, bố trí tủ 2D/3D.",
                    "IO_Network": "I/O vật lý, tag thiết bị, topology và địa chỉ mạng.",
                    "Safety": "Chức năng, vùng an toàn và hồ sơ đánh giá thiết kế.",
                    "Cable": "Cable list, from-to, terminal và bảng đấu nối.",
                    "BOM": "Danh mục vật tư điện.",
                    "Release": "Hồ sơ điện phát hành và hoàn công.",
                }[key])
            elif section == "09_PROG" and key=="Release":
                guide=guidance_for(("PROJECT_ROOT",section,child),language())
                human=guide.title
                desc=bi("Issued packages by purpose, from preliminary to as-built.","Hồ sơ phát hành theo mục đích từ sơ bộ đến hoàn công.")
            else:
                desc = bi("Store " + human.lower() + " records.", vi_desc)
            subfolders = site_subfolders(profile) if section + "/" + child in (GUIDE_SITE, LEGACY_SITE) else ()
            templates = template_names(profile, section + "/" + child) if not virtual else []
            if templates:
                desc += bi(" Template references: ", " Biểu mẫu tham chiếu: ") + ", ".join(templates) + "."
            entry = {"name": child, "title": human, "description": desc, "virtual": virtual,
                     "children": [{"name": sub, "title": sub, "description": bi("Store " + sub.lower() + " records.", FOLDER_DETAILS.get(sub, sub)), "children": []} for sub in subfolders]}
            for subnode in entry["children"]:
                if subnode["name"] == SITE_FEEDBACK:
                    guide = guidance_for(("PROJECT_ROOT", section, child, SITE_FEEDBACK), language())
                    subnode.update(title=guide.title, description=guide.purpose)
                    for nested in FEEDBACK_SUBFOLDERS:
                        g = guidance_for(("PROJECT_ROOT", section, child, SITE_FEEDBACK, nested), language())
                        subnode["children"].append({"name":nested,"title":g.title,"description":g.purpose,"children":[]})
            for stage in release_subfolders(profile,section,child):
                guide=guidance_for(("PROJECT_ROOT",section,child,stage),language())
                entry["children"].append({"name":stage,"title":guide.title,"description":guide.purpose,"children":[]})
            if profile==GUIDE_PROFILE and section=="07_MEC" and child==FLUID_PARENT:
                for system in FLUID_SYSTEMS:
                    guide=guidance_for(("PROJECT_ROOT",section,child,system),language())
                    desc=bi("Optional — created only when selected. ","Tùy chọn — chỉ tạo khi đã chọn. ")+guide.purpose
                    entry["children"].append({"name":system,"title":guide.title,"description":desc,"virtual":True,"children":[]})
            node["children"].append(entry)
        yield node


class FolderStandardsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("standardsPage")
        self.setStyleSheet(themed_style(PAGE_STYLE))
        self.folder = folder_icon()
        self.open_folder = folder_icon(opened=True)
        self._nodes = {}
        self._items = {}
        self._search_snapshot = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 22, 24, 22)
        outer.setSpacing(16)

        header = QHBoxLayout()
        heading = QVBoxLayout()
        heading.setSpacing(4)
        heading.addWidget(plain(bi("Folder standards", "Tiêu chuẩn thư mục"), "standardTitle"))
        heading.addWidget(plain(bi("Engineering project folder reference", "Cấu trúc lưu trữ dự án kỹ thuật (Project Folder Standard)"), "standardSubtitle", True))
        header.addLayout(heading, 1)
        self.profile_picker = QComboBox()
        self.profile_picker.addItem(bi("eMS Standard • 17/12/2026", "eMS Standard • 17/12/2026"), GUIDE_PROFILE)
        self.profile_picker.addItem(bi("Legacy v1.3", "Cây cũ v1.3"), LEGACY_PROFILE)
        self.profile_picker.setMinimumWidth(210)
        self.profile_picker.setObjectName("standardProfile")
        header.addWidget(self.profile_picker, 0, Qt.AlignmentFlag.AlignTop)
        outer.addLayout(header)

        split = QSplitter(Qt.Orientation.Horizontal)
        split.setChildrenCollapsible(False)
        split.setHandleWidth(12)
        outer.addWidget(split, 1)

        left = QFrame()
        left.setObjectName("standardCard")
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 10)
        left_layout.setSpacing(10)
        bar = QFrame()
        bar.setObjectName("standardBar")
        bar_layout = QHBoxLayout(bar)
        bar_layout.setContentsMargins(14, 10, 10, 10)
        bar_layout.setSpacing(6)
        bar_layout.addWidget(plain(bi("Folder tree", "Cây thư mục")), 1)
        expand = QPushButton(bi("+ Expand", "+ Mở rộng"))
        expand.setToolTip(bi("Expand all folders", "Mở rộng tất cả cấp thư mục"))
        collapse = QPushButton(bi("− Collapse", "− Thu gọn"))
        collapse.setToolTip(bi("Collapse all groups", "Thu gọn tất cả nhóm thư mục"))
        bar_layout.addWidget(expand)
        bar_layout.addWidget(collapse)
        left_layout.addWidget(bar)

        controls = QHBoxLayout()
        controls.setContentsMargins(12, 0, 12, 0)
        self.search = QLineEdit()
        self.search.setObjectName("standardSearch")
        self.search.setPlaceholderText(bi("Find folder name, code or purpose…", "Tìm mã, tên hoặc nội dung thư mục…"))
        self.search.setClearButtonEnabled(True)
        self.search.setAccessibleName(bi("Find folders", "Tìm thư mục"))
        controls.addWidget(self.search)
        left_layout.addLayout(controls)

        self.tree = QTreeWidget()
        self.tree.setObjectName("standardTree")
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(17)
        self.tree.setIconSize(QSize(20, 20))
        self.tree.setAlternatingRowColors(True)
        self.tree.setAllColumnsShowFocus(True)
        self.tree.setUniformRowHeights(True)
        self.tree.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tree.setAccessibleName(bi("Standard folder tree", "Cây thư mục tiêu chuẩn"))
        self.tree.header().setStretchLastSection(True)
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tree.setTextElideMode(Qt.TextElideMode.ElideRight)
        tree_layout = QVBoxLayout()
        tree_layout.setContentsMargins(7, 0, 7, 0)
        tree_layout.addWidget(self.tree)
        left_layout.addLayout(tree_layout, 1)

        self.count = plain("", "standardHint")
        count_layout = QHBoxLayout()
        count_layout.setContentsMargins(14, 0, 14, 0)
        count_layout.addWidget(self.count)
        left_layout.addLayout(count_layout)
        split.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(12)

        overview = QFrame()
        overview.setObjectName("standardCard")
        detail = QVBoxLayout(overview)
        detail.setContentsMargins(16, 14, 16, 14)
        detail.setSpacing(8)
        detail.addWidget(plain(bi("Folder information", "Thông tin thư mục"), "standardSection"))
        identity = QHBoxLayout()
        large_icon = QLabel()
        large_icon.setPixmap(folder_icon(48, True).pixmap(QSize(48, 48)))
        identity.addWidget(large_icon, 0, Qt.AlignmentFlag.AlignTop)
        identity_text = QVBoxLayout()
        identity_text.setSpacing(3)
        self.selected_name = plain("", "folderName", True)
        self.selected_title = plain("", "standardSection", True)
        self.selected_description = plain("", "folderPurpose", True)
        identity_text.addWidget(self.selected_name)
        identity_text.addWidget(self.selected_title)
        identity_text.addWidget(self.selected_description)
        identity.addLayout(identity_text, 1)
        detail.addLayout(identity)
        path_row = QHBoxLayout()
        self.selected_path = plain("", "standardPath", True)
        self.selected_path.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        path_row.addWidget(self.selected_path, 1)
        self.copy_button = QPushButton(bi("Copy path", "Sao chép đường dẫn"))
        self.copy_button.setObjectName("standardAction")
        self.copy_button.clicked.connect(self.copy_path)
        path_row.addWidget(self.copy_button, 0, Qt.AlignmentFlag.AlignVCenter)
        detail.addLayout(path_row)
        right_layout.addWidget(overview)

        contents = QFrame()
        contents.setObjectName("standardCard")
        contents_layout = QVBoxLayout(contents)
        contents_layout.setContentsMargins(14, 14, 14, 14)
        contents_layout.setSpacing(10)
        self.guide_tabs = QTabWidget()
        self.guide_tabs.setObjectName("guideTabs")
        self.guide_tabs.setDocumentMode(True)
        contents_layout.addWidget(self.guide_tabs, 1)
        self.guide_scroll = QScrollArea()
        self.guide_scroll.setObjectName("guideScroll")
        self.guide_scroll.setWidgetResizable(True)
        self.guide_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        guide_body = QWidget()
        guide_body.setObjectName("guideBody")
        guide_body.setMinimumWidth(0)
        guide_layout = QVBoxLayout(guide_body)
        guide_layout.setContentsMargins(4, 12, 13, 8)
        guide_layout.setSpacing(11)
        self.guide_values = {}
        self.guide_sections = {}
        for key, title in (
            ("purpose", bi("Purpose", "Mục đích sử dụng")),
            ("documents", bi("What to store", "Tài liệu cần lưu")),
            ("when", bi("When & who", "Khi nào và ai sử dụng")),
            ("outcome", bi("Expected result & filing notes", "Đầu ra và lưu ý quản lý")),
            ("example", bi("Example file / path (illustrative)", "Ví dụ tên file / đường dẫn (minh họa)")),
            ("templates", bi("eMS template references", "Biểu mẫu tham chiếu eMS")),
        ):
            block = QWidget()
            block_layout = QVBoxLayout(block)
            block_layout.setContentsMargins(0, 0, 0, 0)
            block_layout.setSpacing(6)
            block_layout.addWidget(plain(title, "guideHeading", True))
            value = plain("", "guideExample" if key == "example" else "guideText", True)
            value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            value.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
            block_layout.addWidget(value)
            self.guide_values[key] = value
            self.guide_sections[key] = block
            guide_layout.addWidget(block)
        self.guide_scroll.setWidget(guide_body)
        self.guide_tabs.addTab(self.guide_scroll, bi("Usage guide", "Hướng dẫn sử dụng"))
        subfolders = QWidget()
        subfolders_layout = QVBoxLayout(subfolders)
        subfolders_layout.setContentsMargins(0, 10, 0, 0)
        subfolders_layout.setSpacing(8)
        self.contents_title = plain(bi("Folder contents", "Nội dung thư mục"), "standardSection")
        subfolders_layout.addWidget(self.contents_title)
        subfolders_layout.addWidget(plain(bi("Double-click a row to open its guide.", "Nhấp đúp vào một dòng để xem hướng dẫn thư mục."), "standardHint", True))
        self.guide_tabs.addTab(subfolders, bi("Subfolders", "Thư mục con"))
        self.table = QTableWidget(0, 2)
        self.table.setObjectName("standardTable")
        self.table.setHorizontalHeaderLabels([bi("Subfolder", "Thư mục con"), bi("Content / Purpose", "Nội dung / Mục đích")])
        self.table.setWordWrap(True)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setMinimumSectionSize(110)
        self.table.setColumnWidth(0, 205)
        self.table.setMinimumHeight(120)
        self.table.setIconSize(QSize(17, 17))
        self.table.viewport().installEventFilter(self)
        self.table.setToolTip(bi("Double-click a subfolder to view details.", "Nhấp đúp vào thư mục con để mở chi tiết."))
        self.table.horizontalHeader().sectionResized.connect(self.resize_table_rows)
        subfolders_layout.addWidget(self.table, 1)
        right_layout.addWidget(contents, 1)

        notes = QFrame()
        notes.setObjectName("standardNotes")
        notes_layout = QVBoxLayout(notes)
        notes_layout.setContentsMargins(14, 13, 14, 13)
        notes_layout.setSpacing(7)
        notes_layout.addWidget(plain(bi("Storage conventions", "Quy tắc lưu trữ khuyến nghị"), "standardSection"))
        for rule in (
            bi("• Preserve the folder numbering and names created by eMS.", "• Giữ nguyên số thứ tự và tên thư mục do eMS tạo."),
            bi("• Recommended file naming: [ProjectCode]_[Content]_[Rev]_[Date]; retain eMS-generated names.", "• Khuyến nghị: [ProjectCode]_[Content]_[Rev]_[Date]; giữ tên file tự sinh của eMS."),
            bi("• Use R00, R01, R02…; preserve released copies.", "• Quản lý phiên bản R00, R01, R02…; không ghi đè bản đã phát hành."),
            bi("• Keep backups and acceptance records in the right group.", "• Lưu bản backup và hồ sơ nghiệm thu đúng nhóm."),
        ):
            notes_layout.addWidget(plain(rule, "standardRule", True))
        guide_layout.addWidget(notes)
        guide_layout.addStretch(1)
        self.guide_tabs.currentChanged.connect(lambda *_: QTimer.singleShot(0, self.adjust_table_columns))

        split.addWidget(right)
        split.setStretchFactor(0, 46)
        split.setStretchFactor(1, 54)
        split.setSizes([500, 550])

        self.tree.currentItemChanged.connect(self.show_selection)
        self.tree.itemExpanded.connect(lambda item: item.setIcon(0, self.open_folder))
        self.tree.itemCollapsed.connect(lambda item: item.setIcon(0, self.folder))
        self.search.textChanged.connect(self.filter_tree)
        expand.clicked.connect(self.tree.expandAll)
        collapse.clicked.connect(self.collapse_groups)
        self.profile_picker.currentIndexChanged.connect(self.reload_profile)
        self.reload_profile()

    def reload_profile(self, *_):
        self.search.blockSignals(True)
        self.search.clear()
        self.search.blockSignals(False)
        self.tree.blockSignals(True)
        self.tree.clear()
        self._nodes.clear()
        self._items.clear()
        self._search_snapshot = None
        profile = self.profile_picker.currentData()
        self.root_item = self.add_node(
            {"name": "PROJECT_ROOT", "title": bi("Project root", "Cấu trúc gốc"),
             "description": bi("Folders created by eMS when starting a project; software-dependent paths are illustrative.", "Cây thư mục được eMS tạo khi khởi tạo dự án; mục phụ thuộc phần mềm là minh họa."),
             "children": list(folder_nodes(profile))}, self.tree, (),
        )
        self.root_item.setExpanded(True)
        self.root_item.setIcon(0, self.open_folder)
        first = self.root_item.child(0)
        if first:
            first.setExpanded(True)
            first.setIcon(0, self.open_folder)
        self.tree.setCurrentItem(first or self.root_item)
        self.tree.blockSignals(False)
        self.show_selection(self.tree.currentItem())
        self.update_count()

    def add_node(self, node, parent, prefix):
        path = (*prefix, node["name"])
        item = QTreeWidgetItem(parent, [node["name"] + ("  —  " + node["title"] if len(path) == 2 else "")])
        item.setData(0, ROLE, path)
        item.setIcon(0, self.folder)
        item.setToolTip(0, node["name"] + "\n" + node["description"])
        if node["children"]:
            font = item.font(0)
            font.setBold(len(path) <= 2)
            item.setFont(0, font)
        self._nodes[path] = node
        self._items[path] = item
        for child in node["children"]:
            self.add_node(child, item, path)
        return item

    def collapse_groups(self):
        self.tree.collapseAll()
        self.root_item.setExpanded(True)
        if self.tree.currentItem() is not None:
            current = self.tree.currentItem()
            while current.parent() is not None and current.parent() != self.root_item:
                current = current.parent()
            self.tree.setCurrentItem(current)

    def show_selection(self, item, _previous=None):
        if item is None:
            self.selected_name.setText(bi("No matching folders", "Không tìm thấy thư mục"))
            self.selected_title.clear()
            self.selected_title.hide()
            self.selected_description.setText(bi("Try another keyword or clear search.", "Thử từ khóa khác hoặc xóa tìm kiếm."))
            self.selected_path.clear()
            self.copy_button.setEnabled(False)
            self.contents_title.setText(bi("Folder contents", "Nội dung thư mục"))
            self.table.setRowCount(0)
            self.guide_tabs.setCurrentIndex(0)
            self.guide_tabs.setTabVisible(1, False)
            for key, value in self.guide_values.items():
                value.clear()
                self.guide_sections[key].hide()
            return
        path = tuple(item.data(0, ROLE))
        node = self._nodes[path]
        self.selected_name.setText(node["name"])
        guide = guidance_for(path, language())
        self.selected_title.setText(guide.title)
        self.selected_title.show()
        self.selected_description.setText(node["description"].split(" Biểu mẫu tham chiếu: ")[0].split(" Template references: ")[0])
        for key in ("purpose", "documents", "when", "outcome", "example"):
            self.guide_values[key].setText(getattr(guide, key))
            self.guide_sections[key].show()
        refs = template_names(self.profile_picker.currentData(), "/".join(path[1:]))
        self.guide_values["templates"].setText("\n".join(refs))
        self.guide_sections["templates"].setVisible(bool(refs))
        self.guide_tabs.setCurrentIndex(0)
        self.guide_scroll.verticalScrollBar().setValue(0)
        self.selected_path.setText(" / ".join(path))
        self.copy_button.setEnabled(not node.get("virtual", False))
        self.copy_button.setText(bi("Copy path", "Sao chép đường dẫn"))
        children = node["children"]
        optional=path==("PROJECT_ROOT","07_MEC",FLUID_PARENT)
        self.contents_title.setText(bi(f"Optional systems  ·  {len(children)} choices",f"Hệ lưu chất tùy chọn  ·  {len(children)} lựa chọn") if optional else bi(f"Folder contents  ·  {len(children)} subfolders", f"Nội dung thư mục  ·  {len(children)} thư mục con"))
        self.table.setRowCount(len(children))
        for row, child in enumerate(children):
            name = QTableWidgetItem(child["name"])
            name.setData(ROLE, (*path, child["name"]))
            name.setToolTip(child["name"])
            self.table.setItem(row, 0, name)
            purpose = QTableWidgetItem(child["description"])
            purpose.setToolTip(child["description"])
            self.table.setItem(row, 1, purpose)
            self.table.setCellWidget(row, 0, self.table_cell(child["name"], True, row))
            self.table.setCellWidget(row, 1, self.table_cell(child["description"], False, row))
        self.guide_tabs.setTabText(1, bi(f"Options ({len(children)})",f"Tùy chọn ({len(children)})") if optional else bi(f"Subfolders ({len(children)})", f"Thư mục con ({len(children)})"))
        self.guide_tabs.setTabVisible(1, bool(children))
        self.resize_table_rows()

    def table_cell(self, text, with_icon, row):
        cell = QWidget()
        cell.setStyleSheet(themed_style(f"background: {'#F8F7F5' if row % 2 else '#FFFFFF'};"))
        cell.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        layout = QHBoxLayout(cell)
        layout.setContentsMargins(8, 7, 8, 7)
        layout.setSpacing(6)
        if with_icon:
            icon = QLabel()
            icon.setPixmap(self.folder.pixmap(QSize(16, 16)))
            layout.addWidget(icon, 0, Qt.AlignmentFlag.AlignVCenter)
        label = plain(text.replace("_", "_\u200b") if with_icon else text.replace("_", "_\u200b"), "tableText", True)
        label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        layout.addWidget(label, 1)
        return cell

    def resize_table_rows(self, *_):
        for row in range(self.table.rowCount()):
            heights = [36]
            for col in range(2):
                widget = self.table.cellWidget(row, col)
                if widget is not None:
                    label = widget.findChild(QLabel, "tableText")
                    if label:
                        width = max(32, self.table.columnWidth(col) - (40 if col == 0 else 18))
                        heights.append(label.heightForWidth(width) + 17)
            self.table.setRowHeight(row, max(heights))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(0, self.adjust_table_columns)

    def adjust_table_columns(self):
        if hasattr(self, "table"):
            self.table.setColumnWidth(0, max(145, int(self.table.viewport().width() * 0.35)))
            self.resize_table_rows()

    def eventFilter(self, watched, event):
        if watched is self.table.viewport() and event.type() == QEvent.Type.MouseButtonDblClick:
            index = self.table.indexAt(event.position().toPoint())
            if index.isValid() and event.button() == Qt.MouseButton.LeftButton:
                self.open_table_folder(index.row(), index.column())
                return True
        return super().eventFilter(watched, event)

    def open_table_folder(self, row, _column):
        entry = self.table.item(row, 0)
        if entry is None:
            return
        path = tuple(entry.data(ROLE))
        item = self._items[path]
        if item.isHidden():
            self.search.clear()
        ancestor = item.parent()
        while ancestor is not None:
            ancestor.setExpanded(True)
            ancestor = ancestor.parent()
        self.tree.setCurrentItem(item)
        self.tree.scrollToItem(item)

    def copy_path(self):
        item = self.tree.currentItem()
        if item is None:
            return
        path = tuple(item.data(0, ROLE))
        if self._nodes[path].get("virtual"):
            return
        QApplication.clipboard().setText("\\".join(path[1:]) or ".")
        self.copy_button.setText(bi("Copied", "Đã sao chép"))
        QTimer.singleShot(1400, lambda: self.copy_button.setText(bi("Copy path", "Sao chép đường dẫn")))

    @staticmethod
    def normalize(text):
        text = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
        return "".join(ch for ch in text if not unicodedata.combining(ch))

    def filter_tree(self, query):
        query = self.normalize(query.strip())
        if query and self._search_snapshot is None:
            current = self.tree.currentItem()
            self._search_snapshot = (
                {path for path, item in self._items.items() if item.isExpanded()},
                tuple(current.data(0, ROLE)) if current else None,
            )
        if not query:
            for item in self._items.values():
                item.setHidden(False)
            if self._search_snapshot:
                expanded, selected = self._search_snapshot
                for path, item in self._items.items():
                    item.setExpanded(path in expanded)
                self.tree.setCurrentItem(self._items.get(selected, self.root_item))
                self._search_snapshot = None
            self.update_count()
            return

        matches = set()
        for path, node in self._nodes.items():
            if path == ("PROJECT_ROOT",):
                continue
            haystack = self.normalize(" ".join((node["name"], node["title"], node["description"])))
            if query in haystack:
                matches.add(path)
        visible = set()
        for match in matches:
            visible.update(match[:i] for i in range(1, len(match) + 1))
            visible.update(path for path in self._items if path[:len(match)] == match)
        for path, item in self._items.items():
            item.setHidden(path not in visible)
            if path in visible:
                item.setExpanded(True)
        current = self.tree.currentItem()
        if not matches:
            self.tree.setCurrentItem(None)
            self.show_selection(None)
        elif current is None or tuple(current.data(0, ROLE)) not in visible:
            self.tree.setCurrentItem(self._items[next(path for path in self._items if path in matches)])
        self.update_count(len(matches))

    def update_count(self, matches=None):
        folders = len(self._items) - 1
        self.count.setText(
            bi(f"{self.root_item.childCount()} groups  ·  {folders} entries", f"{self.root_item.childCount()} nhóm  ·  {folders} mục") if matches is None
            else bi(f"{matches} matching entries", f"{matches} thư mục khớp tìm kiếm")
        )

