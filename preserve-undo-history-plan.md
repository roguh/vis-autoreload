Undo: edit the buffer in place instead of running :e. In my scratch tests, u undid the reload, uu undid the edit before it, and the cursor stayed put. In ~/src/vis-autoreload/init.lua (I haven't changed it):

     local pos = win.selection.pos or 0
-    if vis:command('e') then
-        win.selection.pos = math.min(pos, win.file.size)
-        vis:info("Reloaded after changes detected " .. win.file.name)
-    end
+    -- Edit in place instead of :e, which drops undo history
+    win.file:delete(0, win.file.size)
+    win.file:insert(0, text)
+    win.file.modified = false
+    win.selection.pos = math.min(pos, win.file.size)
+    vis:info("Reloaded after changes detected " .. win.file.name)

The catch is that :w then refuses after every reload, because vis still has the old timestamp and Lua can't update it. You can either:

- Use :w! after a reload. It skips the check that protects you from overwriting someone else's change.
- Patch vis (my pick, since your build is local). With this in vis-lua.c, plain :w worked after a reload:

                                text_mark_current_revision(file->text);
+                               /* the buffer matches the disk again, so :w shouldn't refuse */
+                               struct stat meta;
+                               if (file->filepath.length > 0 && !stat((char *)file->filepath.data, &meta))
+                                       file->stat = meta;


The patch is against 4f482fe5, your installed version. ~/src/vis is on c989f3ae with a pile of deleted files, so use a clean clone.