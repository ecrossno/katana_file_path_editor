import fnmatch
import os
import glob
import re

from Katana import QtGui, QtCore, QtWidgets
from Katana import UI4, NodegraphAPI, Utils

from qtpy import QtGui, QtCore, QtWidgets

import tx_manager.tx_create_view as tx_create_view

# List of paths to ignore in the file list. This can be populated with commonly used paths that the user doesn't want to see in the editor.
HIDDEN_PATHS = []


class TexturePathEditor(UI4.Tabs.BaseTab):
    def __init__(self, parent=None):
        super(TexturePathEditor, self).__init__(parent)
        self.data_dict = {}
        self.build_ui()
        self.show_hidden_paths = False
        self.update_file_list()

    def build_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)

        self.file_tree_list = QtWidgets.QTreeWidget()
        self.file_tree_list.setHeaderHidden(True)
        self.file_tree_list.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.file_tree_list.setSelectionMode(QtWidgets.QTreeWidget.ExtendedSelection)
        self.file_tree_list.itemSelectionChanged.connect(self.skip_top_level_selection)
        self.context_menu = RightClickMenu(self.file_tree_list)
        self.context_menu.string_replaced.connect(self.update_file_list)
        self.context_menu.made_tx.connect(self.update_file_list)
        self.context_menu.repathed.connect(self.update_file_list)
        self.file_tree_list.customContextMenuRequested.connect(self.show_context_menu)

        footer_layout = QtWidgets.QHBoxLayout()
        self.refresh_btn = QtWidgets.QPushButton("Refresh Image List")
        self.refresh_btn.clicked.connect(self.update_file_list)
        hidden_chbx = QtWidgets.QCheckBox("Hidden Paths")
        hidden_chbx.clicked.connect(self.set_hidden_paths_visible)

        footer_layout.addWidget(self.refresh_btn, 1)
        footer_layout.addWidget(hidden_chbx, 0, QtCore.Qt.AlignRight)

        layout.addWidget(self.file_tree_list)
        layout.addLayout(footer_layout)

    def update_file_list(self):
        self.file_tree_list.clear()
        check_icon = QtWidgets.QApplication.style().standardIcon(QtWidgets.QStyle.SP_DialogApplyButton)
        x_icon = QtWidgets.QApplication.style().standardIcon(QtWidgets.QStyle.SP_BrowserStop)
        bold_font = QtGui.QFont()
        bold_font.setBold(True)
        if self.show_hidden_paths:
            dir_dict = get_all_image_file_data(show_locked=True)
        else:
            dir_dict = get_all_image_file_data(HIDDEN_PATHS)
        for dirname in sorted(dir_dict):
            parent_item = QtWidgets.QTreeWidgetItem(self.file_tree_list)
            parent_item.setText(0, dirname)
            parent_item.setFont(0, bold_font)
            parent_item.setExpanded(True)
            parent_item.setBackground(0, QtGui.QColor(41, 42, 44 ))
            parent_item.setIcon(0, check_icon)
            for path_dict in dir_dict.get(dirname):
                item = QtWidgets.QTreeWidgetItem(parent_item)
                item.setText(0, path_dict.get('basename'))
                item.setData(0, QtCore.Qt.UserRole, path_dict)
                if path_dict.get('exists'):
                    item.setIcon(0, check_icon)
                    continue
                item.setIcon(0, x_icon)
                parent_item.setIcon(0, x_icon)

    def skip_top_level_selection(self):
        for item in self.file_tree_list.selectedItems():
            if item.childCount() > 0:
                item.setSelected(False)

    def set_hidden_paths_visible(self, value):
        self.show_hidden_paths = value
        self.update_file_list()

    def show_context_menu(self, pos):
        if not self.file_tree_list.selectedItems():
            return
        self.context_menu.exec_(QtCore.QPoint(self.file_tree_list.mapToGlobal(pos)))


class RepathDialog(QtWidgets.QDialog):
    def __init__(self, item_list, parent=None):
        super(RepathDialog, self).__init__(parent)
        self.item_list = item_list
        self.build_ui()

    def build_ui(self):
        self.setMinimumSize(500, 130)
        self.setWindowTitle('Repath Selected Window')
        layout = QtWidgets.QVBoxLayout(self)
        path_layout = QtWidgets.QHBoxLayout()

        self.path_edit = QtWidgets.QLineEdit()
        path_label = QtWidgets.QLabel("Repath Directory:")
        file_btn = QtWidgets.QPushButton('...')
        file_btn.clicked.connect(self.open_file_browser)
        path_layout.addWidget(path_label)
        path_layout.addWidget(self.path_edit)
        path_layout.addWidget(file_btn)

        self.subdir_chbx = QtWidgets.QCheckBox("Search subdirectories for Files")
        self.subdir_chbx.setChecked(True)
        self.repath_chbx = QtWidgets.QCheckBox("Repath Currently Resolved Files")
        self.repath_chbx.setChecked(True)

        buttons_layout = QtWidgets.QHBoxLayout()

        apply_btn = QtWidgets.QPushButton("Apply")
        apply_btn.clicked.connect(self.repath_selected)
        preview_btn = QtWidgets.QPushButton("Preview")
        preview_btn.clicked.connect(self.show_preview)
        cancel_btn = QtWidgets.QPushButton("Cancel")
        cancel_btn.clicked.connect(self.close)

        buttons_layout.addWidget(apply_btn)
        buttons_layout.addWidget(preview_btn)
        buttons_layout.addWidget(cancel_btn)

        self.preview_label = QtWidgets.QLabel('')

        layout.addLayout(path_layout)
        layout.addWidget(self.subdir_chbx, 0, QtCore.Qt.AlignCenter)
        layout.addWidget(self.repath_chbx, 0, QtCore.Qt.AlignCenter)
        layout.addWidget(self.preview_label, 0, QtCore.Qt.AlignCenter)
        layout.addLayout(buttons_layout)

    def repath_selected(self):
        repath(
            self.item_list,
            self.path_edit.text(),
            subdirs=self.subdir_chbx.isChecked(),
            force=self.repath_chbx.isChecked()
        )
        self.accept()

    def show_preview(self):
        preview_string = preview_repath(
            self.item_list,
            self.path_edit.text(),
            subdirs=self.subdir_chbx.isChecked(),
            force=self.repath_chbx.isChecked()
        )
        self.preview_label.setText(preview_string)

    def open_file_browser(self):
        filename = UI4.Util.AssetId.BrowseForAsset('', 'Textures Path', True,
                                                   {'fileTypes': 'none', 'acceptDir': True, 'acceptFile': False})
        if filename:
            self.path_edit.setText(filename)


class StringReplaceDialog(QtWidgets.QDialog):

    def __init__(self, item_list, parent=None):
        super(StringReplaceDialog, self).__init__(parent)
        self.item_list = item_list
        self.build_ui()

    def build_ui(self):
        self.setWindowTitle('String Replace Window')
        layout = QtWidgets.QVBoxLayout(self)
        pattern_layout = QtWidgets.QHBoxLayout()
        replace_layout = QtWidgets.QHBoxLayout()
        buttons_layout = QtWidgets.QHBoxLayout()

        self.pattern_edit = QtWidgets.QLineEdit()
        pattern_label = QtWidgets.QLabel("Match String:")
        pattern_layout.addWidget(pattern_label)
        pattern_layout.addWidget(self.pattern_edit)

        self.replace_edit = QtWidgets.QLineEdit()
        replace_label = QtWidgets.QLabel("Replace String:")
        replace_layout.addWidget(replace_label)
        replace_layout.addWidget(self.replace_edit)

        apply_btn = QtWidgets.QPushButton("Apply")
        apply_btn.clicked.connect(self.string_replace_selected)
        preview_btn = QtWidgets.QPushButton("Preview")
        preview_btn.clicked.connect(self.show_preview)
        cancel_btn = QtWidgets.QPushButton("Cancel")
        cancel_btn.clicked.connect(self.close)

        buttons_layout.addWidget(apply_btn)
        buttons_layout.addWidget(preview_btn)
        buttons_layout.addWidget(cancel_btn)

        self.preview_label = QtWidgets.QLabel('')

        layout.addLayout(pattern_layout)
        layout.addLayout(replace_layout)
        layout.addWidget(self.preview_label, 0, QtCore.Qt.AlignCenter)
        layout.addLayout(buttons_layout)

    def string_replace_selected(self):
        string_replace(self.item_list, self.pattern_edit.text(), self.replace_edit.text())
        self.accept()

    def show_preview(self):
        preview_string = preview_string_replace(self.item_list, self.pattern_edit.text(), self.replace_edit.text())
        self.preview_label.setText(preview_string)


class RightClickMenu(QtWidgets.QMenu):
    string_replaced = QtCore.Signal()
    repathed = QtCore.Signal()
    made_tx = QtCore.Signal()

    def __init__(self, parent=None):
        super(RightClickMenu, self).__init__(parent)
        self.parent = parent
        self.build_ui()

    def build_ui(self):
        repath_action = QtWidgets.QAction("Repath", self)
        repath_action.triggered.connect(self.repath_clicked)
        replace_action = QtWidgets.QAction("String_Replace", self)
        replace_action.triggered.connect(self.string_replace_clicked)
        select_action = QtWidgets.QAction("Select Node", self)
        select_action.triggered.connect(self.select_clicked)
        tx_action = QtWidgets.QAction("Make Tx", self)
        tx_action.triggered.connect(self.make_tx_texture)
        self.addAction(repath_action)
        self.addAction(replace_action)
        self.addAction(select_action)
        self.addAction(tx_action)

    def select_clicked(self):
        items = self.parent.selectedItems()
        node_list = []
        for item in items:
            data_dict = item.data(0, QtCore.Qt.UserRole)
            node_list.append(data_dict.get('node'))
        select_nodes(node_list)

    def repath_clicked(self):
        items = self.parent.selectedItems()
        items_list = []
        for item in items:
            items_list.append(item.data(0, QtCore.Qt.UserRole))
        dialog = RepathDialog(items_list)
        if dialog.exec_():
            self.repathed.emit()

    def string_replace_clicked(self):
        items = self.parent.selectedItems()
        items_list = []
        for item in items:
            items_list.append(item.data(0, QtCore.Qt.UserRole))
        dialog = StringReplaceDialog(items_list)
        if dialog.exec_():
            self.string_replaced.emit()

    def make_tx_texture(self):
        items = self.parent.selectedItems()
        items_list = []
        for item in items:
            item_dict = item.data(0, QtCore.Qt.UserRole)
            items_list.append(item_dict.get("full_path"))
        create_window = tx_create_view.TxCreate(items_list, parent=self)
        result = create_window.exec_()
        if result == QtWidgets.QDialog.Accepted:
            failed_list = create_window.failed_file_list
            for item in items:
                item_dict = item.data(0, QtCore.Qt.UserRole)
                full_path = item_dict.get('full_path')
                full_path_wildcard = full_path.replace("<UDIM>", '*')
                failed = False
                for failed_path in failed_list:
                    if fnmatch.fnmatchcase(failed_path, full_path_wildcard):
                        failed = True
                        break
                if failed:
                    continue
                new_path = f"{os.path.splitext(full_path)[0]}.tx"
                item_dict['node'].getParameter('parameters.filename.value').setValue(new_path, 0)

        self.made_tx.emit()


def preview_repath(item_list, repath_dir, subdirs=True, force=True):
    """Given an item list return a message describing how many of the images will be resolved after repathing.

    Args:
        item_list(list): A list of dicts describing info about the selected image paths.
        repath_dir(str): The directory to search under.
        subdirs(bool): Whether to search directories recursively.
        force(bool): Whether to force the repath of already resolved images.

    Returns:
        str: a message describing how many of the images will be resolved after repathing.
    """
    fixed_paths = []
    broken_paths = []
    for path_dict in item_list:
        if path_dict.get('exists') and not force:
            fixed_paths.append(path_dict.get('full_path'))
            continue
        new_path = os.path.join(repath_dir, path_dict.get('basename'))
        if subdirs:
            new_path = os.path.join(repath_dir, '**', path_dict.get('basename'))
        if glob.glob(new_path.replace("<UDIM>", "*"), recursive=True):
            fixed_paths.append(new_path)
            continue
        broken_paths.append(new_path)
    return f"{len(fixed_paths)} paths will be resolved, {len(broken_paths)} paths will be unresolved."


def repath(item_list, repath_dir, subdirs=True, force=True):
    """Repath each file in the item list to the new directory, and apply the new location to the image node.

    Args:
        item_list(list): A list of dicts describing info about the selected image paths.
        repath_dir(str): The directory to search under.
        subdirs(bool): Whether to search directories recursively.
        force(bool): Whether to force the repath of already resolved images.
    """
    for path_dict in item_list:
        if path_dict.get('exists') and not force:
            continue
        new_path = os.path.join(repath_dir, path_dict.get('basename'))
        if subdirs:
            new_path = os.path.join(repath_dir, '**', path_dict.get('basename'))
        new_file = glob.glob(new_path.replace("<UDIM>", "*"), recursive=True)
        if new_file:
            new_file = new_file[0]
        else:
            new_file = os.path.join(repath_dir, path_dict.get('basename'))
        if "<UDIM>" in path_dict.get('basename'):
            new_file = add_udim_flag_to_path(new_file)
        new_file = new_file.replace("\\", "/")
        path_dict.get('node').getParameter('parameters.filename.value').setValue(new_file, 0)


def add_udim_flag_to_path(file_path):
    """Parse the given file path and replace any detected UDIM numbers with the UDIM flag: <UDIM>

    Args:
        file_path(str): The file path to search for UDIMS on.

    Returns:
        str: The new file path with the UDIM flag assigned if it was found. Otherwise return the original path.
    """
    path_list = re.findall(r'(.+\.)(\d+|.+)(\..+)', file_path)
    if not path_list:
        return file_path
    path_list = path_list[0]
    if len(path_list) != 3:
        return file_path
    new_path = path_list[0] + "<UDIM>" + path_list[2]
    return new_path


def preview_string_replace(item_list, pattern, replacement):
    """Given an item list return a message describing how many of the images will be resolved after string replacing.

    Args:
        item_list(list): A list of dicts describing info about the selected image paths.
        pattern(str): the string to search the file path for.
        replacement(str): the string to replace a matched pattern.

    Returns:
        str: a message describing how many of the images will be resolved after string replacing.
    """
    fixed_paths = []
    broken_paths = []
    for path_dict in item_list:
        new_path = path_dict.get('full_path').replace(pattern, replacement)
        if glob.glob(new_path.replace("<UDIM>", "*")):
            fixed_paths.append(new_path)
            continue
        broken_paths.append(new_path)
    return f"{len(fixed_paths)} paths will be resolved, {len(broken_paths)} paths will be unresolved."


def string_replace(item_list, pattern, replacement):
    """Given an item list, search and replace the pattern with the replacement string and apply the change to the node.

        Args:
            item_list(list): A list of dicts describing info about the selected image paths.
            pattern(str): the string to search the file path for.
            replacement(str): the string to replace a matched pattern.
        """
    for path_dict in item_list:
        new_path = path_dict.get('full_path').replace(pattern, replacement)
        path_dict.get('node').getParameter('parameters.filename.value').setValue(new_path, 0)


def select_nodes(node_list):
    """Select the nodes in the node list and set them to editable.

    Args:
        node_list(list): A list of nodes to select and make editable.
    """
    NodegraphAPI.SetAllSelectedNodes(node_list)
    #Running once with the exclusive parameter sets other nodes to not be edited.
    NodegraphAPI.SetNodeEdited(node_list[0], True, exclusive=True)
    for node in node_list:
        NodegraphAPI.SetNodeEdited(node, True)


def get_all_image_file_data(ignore_list=[], show_locked=False):
    """Get all image node filepaths in Katana and return them with relevant info as a dict.

    Args:
        ignore_list(list): A list of filepaths to ignore in the dict
        show_locked(bool): Whether to include image nodes that are locked in the dict

    Returns:
        dict: A dictionary containing the full path, basename, existence, and directory of all valid image nodes.
    """
    shading_nodes = NodegraphAPI.GetAllNodesByType("ArnoldShadingNode")
    dir_dict = {}
    for node in shading_nodes:
        if node.getParameter('nodeType').getValue(0) == 'image':
            path_dict = {}
            file_path = node.getParameter('parameters.filename.value').getValue(0)
            if file_path in ignore_list:
                continue
            if NodegraphAPI.IsNodeLockedByParents(node) and not show_locked:
                continue
            path_dict['full_path'] = file_path
            if glob.glob(path_dict.get('full_path').replace("<UDIM>", "*")):
                path_dict['exists'] = True
            else:
                path_dict['exists'] = False
            path_dict['basename'] = os.path.basename(file_path)
            path_dict['dirname'] = os.path.dirname(file_path)
            path_dict['node'] = node
            if not dir_dict.get(path_dict.get('dirname')):
                dir_dict[path_dict.get('dirname')] = []
            dir_dict[path_dict.get('dirname')].append(path_dict)
    return dir_dict


PluginRegistry = [("KatanaPanel", 2.0, "Custom/Texture Path Editor", TexturePathEditor)]
