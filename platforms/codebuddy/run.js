#!/usr/bin/env node
// platforms/codebuddy/run.js
const { runCodebuddyAutomation } = require('./harvest');
runCodebuddyAutomation().catch(console.error);
