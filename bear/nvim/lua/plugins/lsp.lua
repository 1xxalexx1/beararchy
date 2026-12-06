return {
  -- Configure which language servers to use
  {
    "neovim/nvim-lspconfig",
    opts = {
      servers = {
        -- Lua: you need this for editing your nvim config files
        -- without it, LazyVim config files will show false errors
        lua_ls = {},

        -- Python: pyright gives you type checking and autocomplete
        pyright = {},

        -- C#: for Godot work with .cs files
        omnisharp = {},

        -- GDScript: connects to Godot's built-in LSP
        -- Godot must be running for this to work
        gdscript = {},

        -- Web stuff
        html = {},
        cssls = {},
        ts_ls = {},

        -- Swift: sourcekit-lsp ships with the Xcode/Swift toolchain (not Mason).
        -- Works out of the box for Package.swift projects; for .xcodeproj-only
        -- projects it needs buildServer.json (xcode-build-server) for full results.
        sourcekit = {},
      },
    },
  },

  -- Tell Mason to auto-install these servers
  {
    "mason-org/mason.nvim",
    opts = {
      ensure_installed = {
        -- language servers
        "lua-language-server",
        "pyright",
        "omnisharp",
        "html-lsp",
        "css-lsp",
        "typescript-language-server",

        -- formatters (auto-format your code on save)
        "prettier", -- for HTML/CSS/JS
        "stylua", -- for Lua files
      },
    },
  },
}
