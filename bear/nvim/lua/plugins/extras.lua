return {
  -- better surround (change quotes, brackets, tags)
  { "nvim-mini/mini.surround" },

  -- markdown preview in browser
  {
    "iamcco/markdown-preview.nvim",
    ft = "markdown",
    build = "cd app && npx --yes yarn install",
    config = function()
      vim.g.mkdp_markdown_css = vim.fn.expand("~/.config/nvim/markdown.css")
    end,
  },

  -- render markdown in-buffer (headings, bullets, checkboxes, code blocks)
  {
    "MeanderingProgrammer/render-markdown.nvim",
    dependencies = { "nvim-treesitter/nvim-treesitter", "nvim-tree/nvim-web-devicons" },
    ft = { "markdown" },
    opts = {},
  },

  -- auto-continue list items (-, *, 1.) on Enter
  {
    "dkarter/bullets.vim",
    ft = { "markdown", "text", "gitcommit" },
  },

  -- obsidian vault integration
  {
    "epwalsh/obsidian.nvim",
    version = "*",
    ft = "markdown",
    dependencies = { "nvim-lua/plenary.nvim" },
    opts = {
      workspaces = {
        {
          name = "vault",
          path = "~/Library/Mobile Documents/iCloud~md~obsidian/Documents/Vault",
        },
      },
      templates = {
        folder = "_templates",
      },
      notes_subdir = "zettelkasten",
      new_notes_location = "notes_subdir",
      completion = {
        nvim_cmp = false,
        blink = true,
      },
    },
  },
}
