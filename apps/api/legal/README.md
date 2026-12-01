# Legal HTML package

The seven Emlen reference policies are stored as standalone HTML files, with index.html linking to them. Each file is editable independently. They are reference material, not automatically published Accom policies.

- Edit the relevant .html file, preserving the main element, h1 and section markup (details/summary and div.content). Intro paragraphs and last-updated text are also imported.
- Deploy the dashboard after repository edits. The importer reads the HTML files when the API starts.
- If a policy has already been saved in the dashboard, its saved draft takes precedence over the HTML source. Repository changes never overwrite existing saved drafts or published snapshots. Use the dashboard to edit existing saved content and explicitly publish the reviewed version.
- The Equal Opportunity Statement is a source link only until complete policy text is supplied.

The dashboard stores edits in its database and serves only explicitly reviewed, published snapshots to the public legal index.
