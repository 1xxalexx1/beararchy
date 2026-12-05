-- C / embedded. The lang.clangd extra (lazyvim.json) provides clangd + header switch.
return {
  {
    "neovim/nvim-lspconfig",
    opts = {
      servers = {
        clangd = {
          -- let clangd ask avr-gcc for its system includes
          cmd = {
            "clangd",
            "--background-index",
            "--clang-tidy",
            "--header-insertion=never",
            "--completion-style=detailed",
            "--query-driver=/opt/homebrew/bin/avr-*,/opt/homebrew/bin/*-elf-*",
          },
        },
      },
    },
  },
}
