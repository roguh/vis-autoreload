-- vis-autoreload: reload the focused file when it changes on disk

local M = {}

-- Started here instead of in an INIT handler, because an INIT handler added
-- while INIT is running never fires.
-- vis runs this with $SHELL, which may be fish, so ask for sh.
-- "&& echo" ends the loop once vis is gone. A plain "echo" in the body doesn't:
-- vis ignores SIGPIPE and sh inherits that.
-- Keep the handle in M so it isn't garbage collected: that would stop the timer.
M.timer = vis:communicate('periodic-autoreload', 'exec sh -c "while sleep 2 && echo; do :; done"')

vis.events.subscribe(vis.events.PROCESS_RESPONSE, function(name)
    local win = vis.win
    if name ~= 'periodic-autoreload' or not win or vis.mode ~= vis.modes.NORMAL then return end
    if not win.file.path or win.file.modified then return end

    local disk = io.open(win.file.path, 'rb')
    if not disk then return end

    -- Skip files over 1MB: this rereads the whole file every tick
    if disk:seek('end') > 1 * 1024 * 1024 then disk:close() return end
    disk:seek('set')

    local text = disk:read('*a')
    disk:close()
    if not text or text == win.file:content(0, win.file.size) then return end

    local pos = win.selection.pos or 0
    if vis:command('e') then
        win.selection.pos = math.min(pos, win.file.size)
        vis:info("Reloaded after changes detected " .. win.file.name)
    end
end)

return M
