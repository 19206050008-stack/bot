#!/usr/bin/env node
// platforms/tokengo/run.js
const { runTokenGoAutomation } = require('./harvest');
runTokenGoAutomation().catch(console.error);
