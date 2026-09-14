const { test } = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');

function setup() {
    const fields = {};
    const stored = {};
    const requests = [];
    const context = vm.createContext({
        document: {addEventListener() {}, getElementById: id => fields[id],
            createElement: () => ({set textContent(value) {this.innerHTML = value.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');}})},
        localStorage: {setItem: (k, v) => stored[k] = v}, console,
        fetch: async (url, options) => {
            requests.push({url, body: JSON.parse(options.body)});
            return {ok: true, json: async () => ({preview_id: 'preview-1', case_id: 'case-1', patient_name: 'Alex'})};
        },
    });
    vm.runInContext(fs.readFileSync('web/app.js', 'utf8') + '\nglobalThis.App = NeuroSim;', context);
    const app = Object.create(context.App.prototype);
    app.settings = {llmProvider: 'openai', llmModel: 'chosen-model'};
    app.llmApiKey = 'private-key';
    app.showToast = () => {};
    app.renderRAGPreview = () => {};
    app.initializeEncounterFromStart = () => {};
    fields.ragCaseQuery = {value: 'Numb hand'};
    fields.ragPersonaPreset = {value: 'guarded'};
    fields.ragDifficultyInput = {value: '6'};
    fields.ragPreviewBtn = {};
    fields.ragStartBtn = {};
    app.ragCorpusFiles = [];
    return {app, fields, stored, requests};
}

test('scratch preview skips uploads and starts the exact preview', async () => {
    const {app, requests} = setup();
    await app.previewRAGCase();
    assert.equal(requests[0].url, '/api/cases/generate');
    assert.equal(requests[0].body.mode, undefined);
    assert.equal(requests[0].body.corpus_id, undefined);
    assert.equal(requests[0].body.api_key, 'private-key');
    assert.equal(requests[0].body.model, 'chosen-model');
    await app.startRAGSessionFromPreview();
    assert.equal(requests[1].url, '/api/session/start_generated');
    assert.equal(requests[1].body.preview_id, 'preview-1');
    assert.equal(requests[1].body.case_query, undefined);
});

test('materials preview sends its uploaded corpus ID', async () => {
    const {app, fields, requests} = setup();
    app.ensureRAGCorpusUploaded = async () => 'corpus-1';
    await app.previewRAGCase();
    assert.equal(requests[0].body.corpus_id, 'corpus-1');
});

test('saving preferences excludes credentials', () => {
    const {app, fields, stored} = setup();
    fields.llmProviderSelect = {value: 'anthropic'};
    fields.llmModelInput = {value: 'chosen-claude'};
    fields.llmApiKeyInput = {value: 'private-key'};
    app.saveSettings();
    assert.equal(app.llmApiKey, 'private-key');
    assert.ok(!stored['virtualsp-settings'].includes('private-key'));
    assert.equal(JSON.parse(stored['virtualsp-settings']).llmModel, 'chosen-claude');
});

test('file changes invalidate the old preview and HTML is escaped', () => {
    const {app, fields} = setup();
    app.ragPreviewCase = {preview_id: 'old'};
    app.invalidateRAGCorpusUploadCache();
    assert.equal(app.ragPreviewCase, null);
    assert.equal(fields.ragStartBtn.disabled, true);
    assert.equal(app.escapeHtml('<img onerror=alert(1)>'), '&lt;img onerror=alert(1)&gt;');
});


test('chief complaint is required even when files are selected', async () => {
    const {app, fields, requests} = setup();
    fields.ragCaseQuery.value = '   ';
    app.ragCorpusFiles = [{name: 'lecture.txt'}];
    app.ensureRAGCorpusUploaded = () => {throw Error('Must validate complaint before upload');};
    await app.previewRAGCase();
    assert.equal(requests.length, 0);
});
