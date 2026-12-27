"""Read-only folder standard browser, driven by the project creation schema."""

import unicodedata

from PySide6.QtCore import QEvent, Qt, QSize, QTimer
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication, QAbstractItemView, QFrame, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QPushButton, QSplitter, QTableWidget,
    QTableWidgetItem, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget, QSizePolicy,
)

from project_core import TREE, SUBFOLDERS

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

ROLE = Qt.ItemDataRole.UserRole
PAGE_STYLE = """
QWidget#standardsPage { background: #f1f5f9; }
QWidget#standardsPage QLabel { background: transparent; }
QLabel#standardTitle { font-size: 26px; font-weight: 700; color: #142b46; }
QLabel#standardSubtitle { color: #62748a; font-size: 13px; }
QLabel#standardTag { background: #e1edfd; border: 1px solid #c5d9f4;
    border-radius: 8px; color: #19569c; padding: 7px 12px; font-weight: 600; }
QFrame#standardCard { background: white; border: 1px solid #dbe4ee; border-radius: 12px; }
QFrame#standardBar { background: #11365d; border-top-left-radius: 11px; border-top-right-radius: 11px; }
QFrame#standardBar QLabel { color: white; font-size: 15px; font-weight: 600; }
QFrame#standardBar QPushButton { background: #244b73; border: 1px solid #527495;
    color: white; padding: 6px 10px; border-radius: 6px; font-size: 12px; }
QFrame#standardBar QPushButton:hover { background: #34618a; }
QLabel#standardSection { font-weight: 700; font-size: 15px; color: #193c61; }
QLabel#folderName { font-size: 19px; font-weight: 700; color: #142b46; }
QLabel#folderPurpose { font-size: 14px; color: #243c54; }
QLabel#standardPath { font-size: 12px; color: #52667e; }
QLabel#standardHint { font-size: 12px; color: #64748b; }
QLabel#standardRule { font-size: 13px; color: #28445e; }
QFrame#standardNotes { background: #edf5fd; border: 1px solid #d4e5fa; border-radius: 10px; }
QPushButton#standardAction { color: #245c9b; background: #f5f9ff; border: 1px solid #cbdcf0;
    border-radius: 6px; padding: 7px 10px; font-size: 12px; }
QPushButton#standardAction:hover { background: #e5efff; }
QLineEdit#standardSearch { border: 1px solid #cdd9e8; border-radius: 7px; padding: 8px 10px;
    background: #f9fbfe; }
QLineEdit#standardSearch:focus { border: 1px solid #3679ba; background: white; }
QTreeWidget#standardTree { border: 0; background: white; alternate-background-color: #f5f8fc;
    outline: 0; font-size: 14px; }
QTreeWidget#standardTree::item { height: 26px; padding: 2px 4px; border-radius: 4px; }
QTreeWidget#standardTree::item:hover { background: #eaf2fd; }
QTreeWidget#standardTree::item:selected { background: #d7e9ff; color: #163c68; }
QTableWidget#standardTable { background: white; alternate-background-color: #f5f8fc;
    border: 1px solid #dce5ef; gridline-color: #e7edf5; font-size: 13px; }
QTableWidget#standardTable QHeaderView::section { background: #e6f0fc; color: #244766;
    border: 0; border-bottom: 1px solid #d5e3f2; padding: 9px 8px; font-weight: 600; }
QTableWidget#standardTable::item { padding: 0; }
QLabel#tableText { font-size: 13px; color: #243c54; }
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


def folder_nodes(tree=TREE, subfolders=SUBFOLDERS):
    """Yield the display tree using the same relative names as create_project."""
    for section, children in tree.items():
        title, description = SECTION_DETAILS.get(section, (section, "Hồ sơ của nhóm dự án này."))
        node = {"name": section, "title": title, "description": description, "children": []}
        for index, child in enumerate(children):
            entry = {
                "name": f"{section[:2]}.{index:02d}. {child}",
                "title": child,
                "description": FOLDER_DETAILS.get(child, f"Lưu trữ hồ sơ {child}."),
                "children": [
                    {"name": sub, "title": sub, "description": FOLDER_DETAILS.get(sub, f"Lưu trữ hồ sơ {sub}."), "children": []}
                    for sub in subfolders.get((section, child), ())
                ],
            }
            node["children"].append(entry)
        yield node


class FolderStandardsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("standardsPage")
        self.setStyleSheet(PAGE_STYLE)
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
        heading.addWidget(plain("Tiêu chuẩn thư mục", "standardTitle"))
        heading.addWidget(plain("Cấu trúc lưu trữ dự án kỹ thuật (Project Folder Standard)", "standardSubtitle", True))
        header.addLayout(heading, 1)
        header.addWidget(plain(f"eMS Standard  ·  {len(TREE)} nhóm", "standardTag"), 0, Qt.AlignmentFlag.AlignTop)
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
        bar_layout.addWidget(plain("Cây thư mục"), 1)
        expand = QPushButton("+ Mở rộng")
        expand.setToolTip("Mở rộng tất cả cấp thư mục")
        collapse = QPushButton("− Thu gọn")
        collapse.setToolTip("Thu gọn tất cả nhóm thư mục")
        bar_layout.addWidget(expand)
        bar_layout.addWidget(collapse)
        left_layout.addWidget(bar)

        controls = QHBoxLayout()
        controls.setContentsMargins(12, 0, 12, 0)
        self.search = QLineEdit()
        self.search.setObjectName("standardSearch")
        self.search.setPlaceholderText("Tìm mã, tên hoặc nội dung thư mục…")
        self.search.setClearButtonEnabled(True)
        self.search.setAccessibleName("Tìm thư mục")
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
        self.tree.setAccessibleName("Cây thư mục tiêu chuẩn")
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
        detail.addWidget(plain("Thông tin thư mục", "standardSection"))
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
        self.copy_button = QPushButton("Sao chép đường dẫn")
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
        self.contents_title = plain("Nội dung thư mục", "standardSection")
        contents_layout.addWidget(self.contents_title)
        self.table = QTableWidget(0, 2)
        self.table.setObjectName("standardTable")
        self.table.setHorizontalHeaderLabels(["Thư mục con", "Nội dung / Mục đích"])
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
        self.table.setToolTip("Nhấp đúp vào thư mục con để mở chi tiết.")
        self.table.horizontalHeader().sectionResized.connect(self.resize_table_rows)
        contents_layout.addWidget(self.table, 1)
        self.leaf_hint = plain("Không có thư mục con trong tiêu chuẩn mặc định.", "standardHint", True)
        self.leaf_hint.hide()
        contents_layout.addWidget(self.leaf_hint)
        right_layout.addWidget(contents, 1)

        notes = QFrame()
        notes.setObjectName("standardNotes")
        notes_layout = QVBoxLayout(notes)
        notes_layout.setContentsMargins(14, 13, 14, 13)
        notes_layout.setSpacing(7)
        notes_layout.addWidget(plain("Quy tắc lưu trữ khuyến nghị", "standardSection"))
        for rule in (
            "• Giữ nguyên số thứ tự và tên thư mục do eMS tạo.",
            "• Đặt tên file: [ProjectCode]_[Content]_[Rev]_[Date].",
            "• Quản lý phiên bản R00, R01, R02…; không ghi đè bản đã phát hành.",
            "• Lưu bản backup và hồ sơ nghiệm thu đúng nhóm.",
        ):
            notes_layout.addWidget(plain(rule, "standardRule", True))
        right_layout.addWidget(notes)

        split.addWidget(right)
        split.setStretchFactor(0, 46)
        split.setStretchFactor(1, 54)
        split.setSizes([500, 550])

        self.root_item = self.add_node(
            {"name": "PROJECT_ROOT", "title": "Cấu trúc gốc", "description": "Cây thư mục được tạo tự động khi khởi tạo dự án trong eMS.", "children": list(folder_nodes())},
            self.tree, (),
        )
        self.root_item.setExpanded(True)
        first = self.root_item.child(0)
        if first:
            first.setExpanded(True)
            self.tree.setCurrentItem(first)
        else:
            self.tree.setCurrentItem(self.root_item)

        self.tree.currentItemChanged.connect(self.show_selection)
        self.tree.itemExpanded.connect(lambda item: item.setIcon(0, self.open_folder))
        self.tree.itemCollapsed.connect(lambda item: item.setIcon(0, self.folder))
        self.search.textChanged.connect(self.filter_tree)
        expand.clicked.connect(self.tree.expandAll)
        collapse.clicked.connect(self.collapse_groups)
        self.root_item.setIcon(0, self.open_folder)
        if first:
            first.setIcon(0, self.open_folder)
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
            self.selected_name.setText("Không tìm thấy thư mục")
            self.selected_title.clear()
            self.selected_title.hide()
            self.selected_description.setText("Thử từ khóa khác hoặc xóa tìm kiếm.")
            self.selected_path.clear()
            self.copy_button.setEnabled(False)
            self.contents_title.setText("Nội dung thư mục")
            self.table.setRowCount(0)
            self.table.hide()
            self.leaf_hint.hide()
            return
        path = tuple(item.data(0, ROLE))
        node = self._nodes[path]
        self.selected_name.setText(node["name"])
        self.selected_title.setText(node["title"] if node["title"] != node["name"] else "")
        self.selected_title.setVisible(node["title"] != node["name"])
        self.selected_description.setText(node["description"])
        self.selected_path.setText(" / ".join(path))
        self.copy_button.setEnabled(True)
        self.copy_button.setText("Sao chép đường dẫn")
        children = node["children"]
        self.contents_title.setText(f"Nội dung thư mục  ·  {len(children)} thư mục con")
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
        self.table.setVisible(bool(children))
        self.leaf_hint.setVisible(not children)
        self.resize_table_rows()

    def table_cell(self, text, with_icon, row):
        cell = QWidget()
        cell.setStyleSheet(f"background: {'#f5f8fc' if row % 2 else '#ffffff'};")
        cell.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        layout = QHBoxLayout(cell)
        layout.setContentsMargins(8, 7, 8, 7)
        layout.setSpacing(6)
        if with_icon:
            icon = QLabel()
            icon.setPixmap(self.folder.pixmap(QSize(16, 16)))
            layout.addWidget(icon, 0, Qt.AlignmentFlag.AlignVCenter)
        label = plain(text, "tableText", True)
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
        QApplication.clipboard().setText("\\".join(path[1:]) or ".")
        self.copy_button.setText("Đã sao chép")
        QTimer.singleShot(1400, lambda: self.copy_button.setText("Sao chép đường dẫn"))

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
            f"{len(TREE)} nhóm  ·  {folders} thư mục" if matches is None
            else f"{matches} thư mục khớp tìm kiếm"
        )
