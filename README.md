# File Path Manager Tab

## Description

A Katana tab that parses the katana file for image nodes, and allows the user to make batch edits to the file path parameters on those nodes. Modelled after Maya's "Texture Path Editor". Also supports the creation of textures using my tx_manager.

![](img/ScreenShot1.PNG)



https://github.com/user-attachments/assets/4922d1b8-052f-4086-8608-70160f0233b3



## Features

- **Image Node Discovery** - Automatically finds all Arnold image nodes in the current Katana scene and displays them in a tree organized by directory
- **Batch Repath** - Search for textures in a new directory, with optional recursive subdirectory search and preview before applying
- **String Replace** - Find and replace text patterns across file paths in bulk, with preview support
- **UDIM Support** - Handles UDIM texture paths (e.g. `texture.<UDIM>.tx`)
- **Path Status Icons** - Visual indicators showing whether each file exists on disk or is missing
- **Node Selection** - Right-click to select and mark the corresponding Katana nodes as editable
- **Texture Conversion** - Convert textures to Arnold's optimized `.tx` format via integration with tx_manager
- **Hidden Paths** - Toggle visibility of commonly-ignored paths via the `HIDDEN_PATHS` config list

## Installation

1. Place the `katana_file_path_editor_tab` directory into your Katana plugin/tab path
2. Ensure `tx_manager` is available on your Python path (required for texture conversion)
3. Restart Katana or reload plugins

## Usage

1. In Katana, open the tab from **Custom > Texture Path Editor**
2. The tab automatically scans the scene for Arnold image nodes
3. Click **Refresh Image List** to update after scene changes
4. Right-click any entry for options:
   - **Repath** - Point selected files to a new directory
   - **String Replace** - Batch find/replace on paths
   - **Select Node** - Jump to the node in the nodegraph
   - **Make Tx** - Convert selected textures to `.tx` format

## Dependencies

- [Katana](https://www.foundry.com/products/katana) (The Foundry)
- PyQt / qtpy (bundled with Katana)
- [tx_manager](https://github.com/ecrossno/tx_manager) (for `.tx` texture conversion)

## License

MIT
