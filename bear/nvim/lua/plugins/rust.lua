return {
  -- Rust LSP + tools
  {
    "mrcjkb/rustaceanvim",
    version = "^5",
    lazy = false, -- loads when needed by filetype
    ft = { "rust" },
    opts = {
      server = {
        on_attach = function(client, bufnr)
          -- Keymaps (set only for rust buffers)
          local map = function(keys, func, desc)
            vim.keymap.set("n", keys, func, { buffer = bufnr, desc = "Rust: " .. desc })
          end

          map("K", vim.lsp.buf.hover, "Hover Docs")
          map("gd", vim.lsp.buf.definition, "Go to Definition")
          map("gr", vim.lsp.buf.references, "References")
          map("<leader>ca", vim.lsp.buf.code_action, "Code Action")
          map("<leader>rn", vim.lsp.buf.rename, "Rename")
          map("<leader>fm", function()
            vim.lsp.buf.format({ async = true })
          end, "Format")

          -- rustaceanvim-specific
          map("<leader>re", function()
            vim.cmd.RustLsp("expandMacro")
          end, "Expand Macro")
          map("<leader>rd", function()
            vim.cmd.RustLsp("openDocs")
          end, "Open Docs")
          map("<leader>rr", function()
            vim.cmd.RustLsp("runnables")
          end, "Runnables")
          map("<leader>rt", function()
            vim.cmd.RustLsp("testables")
          end, "Testables")
          map("<leader>rc", function()
            vim.cmd.RustLsp("openCargo")
          end, "Open Cargo.toml")
        end,

        default_settings = {
          ["rust-analyzer"] = {
            cargo = {
              allFeatures = true,
            },
            checkOnSave = {
              command = "clippy", -- use clippy instead of check
            },
            inlayHints = {
              bindingModeHints = { enable = true },
              chainingHints = { enable = true },
              closureReturnTypeHints = { enable = "always" },
              parameterHints = { enable = true },
              typeHints = { enable = true },
            },
          },
        },
      },
    },
    config = function(_, opts)
      vim.g.rustaceanvim = vim.tbl_deep_extend("force", {}, opts)
    end,
  },

  -- Treesitter (add "rust" to your existing config, or standalone)
  {
    "nvim-treesitter/nvim-treesitter",
    opts = function(_, opts)
      opts.ensure_installed = opts.ensure_installed or {}
      vim.list_extend(opts.ensure_installed, { "rust", "toml" })
    end,
  },
}
