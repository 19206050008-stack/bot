#!/usr/bin/env node
// platforms/kiro/run.js
const { runKiroAutomation } = require('./harvest');
runKiroAutomation().catch(console.error);
