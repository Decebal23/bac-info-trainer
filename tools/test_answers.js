// Self-check for typed-answer matching: node tools/test_answers.js
const fs = require("fs");
const src = fs.readFileSync(__dirname + "/../js/app.js", "utf8");
const grab = (n) => src.match(new RegExp("  function " + n + "\\([\\s\\S]*?\\n  }"))[0];
eval(grab("normAns") + grab("multiOk"));
const Q = {};
for (const i of JSON.parse(fs.readFileSync(__dirname + "/../data/questions.json", "utf8")).items) Q[i.id] = i;
let fail = 0;
const t = (id, inp, exp) => { const r = multiOk(Q[id], inp); if (r !== exp) { fail++; console.log("FAIL", id, inp, r); } };
t("2019_Special_session_var_01|II.1b", "45 46 47", true);
t("2019_Special_session_var_01|II.1b", "45, 46", false);
t("2019_Special_session_var_01|II.1b", "45 45 46", false);
t("2019_Special_session_var_01|II.1b", "45 46 50", false);
t("2017_Special_session_var_03|I.2b", "2 4, 4 2, 4 5, 7 7", true);
t("2017_Special_session_var_03|I.2b", "2 4, 4 2, 9 9, 7 7", false);
t("2019_August_var_02|II.1b", "11, 101, 1100", true);
console.log(fail ? fail + " failed" : "all ok");
process.exit(fail ? 1 : 0);
