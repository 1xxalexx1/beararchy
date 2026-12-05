-- Options are automatically loaded before lazy.nvim startup
-- Default options that are always set: https://github.com/LazyVim/LazyVim/blob/main/lua/lazyvim/config/options.lua
-- Add any additional options here
--
--
vim.lsp.handlers["$/progress"] = function() end
vim.opt.spelllang = { "sk", "en" }
vim.opt.wrap = true -- wrap long lines onto the next visual screen line
vim.opt.linebreak = true -- wrap at word boundaries, not mid-word
vim.opt.whichwrap = "b,s,h,l,<,>,[,]" -- j/k/arrow keys move by screen line when wrapping
