impl Browser {
    /// Mirror an observed top-level location without issuing a second load,
    /// editing text under the user's caret, or dismissing an open panel.
    pub fn native_commit_location(&mut self, uri: &str, replace: bool) {
        let tab = &mut self.tabs[self.current];
        if tab.url() == uri { return; }
        if replace && !tab.entries.is_empty() {
            tab.entries[tab.cursor] = String::from(uri);
        } else {
            tab.visit(String::from(uri));
        }
        tab.page_title.clear();
        self.history.retain(|entry| entry != uri);
        self.history.insert(0, String::from(uri));
        self.history.truncate(128);
    }
}
