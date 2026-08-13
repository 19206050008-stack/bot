#!/usr/bin/env node
// platforms/claudefire/run.js
const { runCloudflareAutomation } = require('./harvest');
runCloudflareAutomation().catch(console.error);
