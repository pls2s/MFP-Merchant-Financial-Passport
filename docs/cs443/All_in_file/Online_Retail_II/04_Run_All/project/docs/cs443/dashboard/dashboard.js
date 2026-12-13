const byId = id => document.getElementById(id);
const filters = byId('filters');
const months = [...new Set(data.totals.map(row => row[0]))].sort();
const countries = [...new Set(data.totals.map(row => row[1]))].sort();
const monthLabel = month => String(month).replace(/^(\d{4})(\d{2})$/, '$1-$2');
const money = new Intl.NumberFormat('en-GB', { style: 'currency', currency: 'GBP' });
const integer = new Intl.NumberFormat('en-GB');
const colors = ['#12675b', '#ac4a28', '#2869a2', '#9c6a16'];
const periods = ['ก่อน 06:00', '06:00–11:59', '12:00–16:59', '17:00–23:59'];

function options(id, values, label) {
  byId(id).replaceChildren(...values.map(value => new Option(label(value), value)));
}
options('country', ['', ...countries], value => value || 'ทุกประเทศ');
options('start', months, monthLabel);
options('end', months, monthLabel);

function reset() {
  byId('country').value = '';
  byId('start').value = months[0];
  byId('end').value = months.at(-1);
  byId('partial').checked = false;
}

function group(rows, key) {
  const groups = new Map();
  for (const row of rows) {
    const label = key(row);
    if (!groups.has(label)) groups.set(label, []);
    groups.get(label).push(row);
  }
  return groups;
}

const sum = (rows, column) => rows.reduce((total, row) => total + Number(row[column]), 0);
const bar = (x, y, name, extra = {}) => ({ type: 'bar', x, y, name, ...extra });
const line = (x, y, name, extra = {}) => ({ type: 'scatter', mode: 'lines+markers', x, y, name, ...extra });

function chart(id, traces, layout = {}) {
  const node = byId(id);
  if (!traces.some(trace => trace.x?.length && trace.y?.length)) {
    if (node._fullLayout) Plotly.purge(node);
    node.replaceChildren(Object.assign(document.createElement('div'), {
      className: 'empty', textContent: 'ไม่มีข้อมูลตามช่วงหรือประเทศที่เลือก',
    }));
    return Promise.resolve();
  }
  if (node.querySelector('.empty')) node.replaceChildren();
  return Plotly.react(node, traces, {
    font: { family: 'system-ui, sans-serif', color: '#192e2c', size: 11 },
    margin: { l: 52, r: 40, t: 12, b: 58 },
    xaxis: { automargin: true, type: 'category' }, yaxis: { automargin: true, gridcolor: '#e4ebe6' },
    colorway: colors, paper_bgcolor: '#fff', plot_bgcolor: '#fff',
    legend: { orientation: 'h', y: -0.24 }, ...layout,
  }, { responsive: true, displaylogo: false, scrollZoom: false });
}

function market(id, rows, metrics) {
  const x = rows.map(row => monthLabel(row.month_key));
  return chart(id, metrics.map(([key, label]) => line(
    x, rows.map(row => row[key] === '' ? null : Number(row[key])), label,
    id === 'Q7' ? { customdata: rows.map(row => row.ons_j4mc_online_pct),
      hovertemplate: '%{x}<br>YoY %{y:.2f}%<br>J4MC %{customdata}%<extra>%{fullData.name}</extra>' } : {},
  )), { yaxis: { ticksuffix: '%', automargin: true } });
}

async function render() {
  const country = byId('country').value;
  const start = Number(byId('start').value);
  const end = Number(byId('end').value);
  const fullMonths = new Set(data.totals.filter(row => row[2]).map(row => row[0]));
  const time = month => month >= start && month <= end && (byId('partial').checked || fullMonths.has(month));
  const place = name => !country || country === name;
  const selected = row => time(row[0]) && place(row[1]);
  const totals = data.totals.filter(selected);
  const orders = data.orders.filter(selected);
  const orderCount = new Set(orders.map(row => row[2])).size;
  const net = sum(totals, 3);
  const cancellation = sum(totals, 4);
  const gross = net + cancellation;
  const metrics = [
    ['ยอดขายขั้นต้น', money.format(gross)], ['ยอดยกเลิก', money.format(cancellation)],
    ['ยอดขายสุทธิ', money.format(net)], ['คำสั่งซื้อ', integer.format(orderCount)],
    ['ยอดต่อคำสั่งซื้อ', orderCount ? money.format(gross / orderCount) : '—'],
  ];
  byId('cards').replaceChildren(...metrics.map(([label, value]) => {
    const item = document.createElement('div');
    const number = document.createElement('strong');
    number.textContent = value;
    item.append(label, number);
    return item;
  }));
  byId('status').textContent = start > end
    ? 'เดือนเริ่มต้นต้องอยู่ก่อนหรือเท่ากับเดือนสิ้นสุด'
    : `${country || 'ทุกประเทศ'} · ${monthLabel(start)} ถึง ${monthLabel(end)} · ${byId('partial').checked ? 'รวม' : 'ตัด'}เดือนที่ข้อมูลไม่เต็ม`;

  const monthly = [...group(totals, row => row[0])].sort((a, b) => a[0] - b[0]);
  const quarters = group(totals, row => `${Math.floor(row[0] / 100)} Q${Math.ceil(row[0] % 100 / 3)}`);
  const quarterLabels = [...quarters.keys()].sort();
  const q1 = chart('Q1', [
    line(monthly.map(([month]) => monthLabel(month)), monthly.map(([, rows]) => sum(rows, 3)), 'รายเดือน'),
    bar(quarterLabels, quarterLabels.map(key => sum(quarters.get(key), 3)), 'รายไตรมาส', { visible: false }),
  ], {
    showlegend: false,
    yaxis: { tickprefix: '£', rangemode: 'tozero', automargin: true },
    margin: { l: 52, r: 24, t: 40, b: 45 },
    updatemenus: [{
      type: 'buttons', direction: 'right', x: 0, y: 1.18,
      buttons: [
        { label: 'รายเดือน', method: 'restyle', args: [{ visible: [true, false] }] },
        { label: 'รายไตรมาส', method: 'restyle', args: [{ visible: [false, true] }] },
      ],
    }],
  });

  const products = [...group(data.products.filter(selected), row => row[2])]
    .map(([code, rows]) => [code, sum(rows, 3)])
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, 10);
  let cumulative = 0;
  const codes = products.map(([code]) => code);
  const q2 = chart('Q2', [
    bar(codes, products.map(row => row[1]), 'ยอดสุทธิ'),
    line(codes, products.map(([, value]) => net ? (cumulative += value) * 100 / net : null),
      'สัดส่วนสะสม', { yaxis: 'y2' }),
  ], { xaxis: { type: 'category' }, yaxis: { tickprefix: '£', rangemode: 'tozero', automargin: true },
    yaxis2: { overlaying: 'y', side: 'right', ticksuffix: '%', rangemode: 'tozero', automargin: true } });

  const customerMonths = [...group(data.customers.filter(row => selected(row) && row[0] >= 201001),
    row => row[0])].sort((a, b) => a[0] - b[0]);
  const cohortX = customerMonths.map(([month]) => monthLabel(month));
  const q3 = chart('Q3', [
    bar(cohortX, customerMonths.map(([month, rows]) =>
      new Set(rows.filter(row => row[3] === month).map(row => row[2])).size), 'ลูกค้าใหม่'),
    line(cohortX, customerMonths.map(([month, rows]) => sum(rows, 4)
      ? sum(rows.filter(row => row[3] < month), 4) * 100 / sum(rows, 4) : null),
    'ยอดจากลูกค้าเดิม', { yaxis: 'y2' }),
  ], { yaxis2: { overlaying: 'y', side: 'right', ticksuffix: '%', range: [0, 100], automargin: true } });

  const topMarkets = data.Q4.filter(row => row.year === '2011' && row.country_name !== 'United Kingdom')
    .slice(0, 6).map(row => row.country_name);
  const marketNames = ['United Kingdom', ...(country ? (country === 'United Kingdom' ? [] : [country]) : topMarkets)];
  const comparable = data.Q4.filter(row => marketNames.includes(row.country_name));
  const q4 = chart('Q4', ['2010', '2011'].map(year => {
    const rows = new Map(comparable.filter(row => row.year === year).map(row => [row.country_name, row]));
    return bar(marketNames, marketNames.map(name => Number(rows.get(name)?.avg_order_value) || null), year, {
      customdata: marketNames.map(name => [rows.get(name)?.net_sales, rows.get(name)?.distinct_customers]),
      hovertemplate: '%{x}<br>ต่อคำสั่งซื้อ £%{y:,.2f}<br>ยอดสุทธิ £%{customdata[0]}<br>ลูกค้าที่ระบุได้ %{customdata[1]}<extra>%{fullData.name}</extra>',
    });
  }), { yaxis: { tickprefix: '£', automargin: true } });

  const days = group(data.dates.filter(row => time(row[0])), row => row[2]);
  const weekdays = [...days.keys()].sort((a, b) => a - b);
  const weekdayOrders = group(orders, row => row[4]);
  const q5 = chart('Q5', [{
    type: 'heatmap', colorscale: [[0, '#edf5ee'], [1, '#12675b']],
    x: periods, y: weekdays.map(day => days.get(day)[0][3]),
    z: weekdays.map(day => periods.map((_, period) =>
      new Set((weekdayOrders.get(day) || []).filter(row => row[5] === period).map(row => row[2])).size / days.get(day).length)),
    hovertemplate: '%{y} %{x}<br>%{z:.2f} คำสั่งซื้อต่อวัน<extra></extra>',
  }]);

  const gaps = data.Q6.filter(row => time(Number(row.month_key)) && place(row.country_name)
    && row.cancel_rate_pct !== '' && Number(row.cancel_amount) > 0)
    .sort((a, b) => Number(b.cancel_rate_pct) - Number(a.cancel_rate_pct)
      || Number(b.cancel_amount) - Number(a.cancel_amount)).slice(0, 10).reverse();
  const q6 = chart('Q6', [bar(
    gaps.map(row => Number(row.cancel_rate_pct)),
    gaps.map(row => `${row.stock_code} · ${row.country_name} · ${monthLabel(row.month_key)}`),
    'อัตรายกเลิก', { orientation: 'h', customdata: gaps.map(row => [row.cancel_amount, row.cancel_invoices]),
      hovertemplate: '%{y}<br>%{x:.2f}%<br>ยอดยกเลิก £%{customdata[0]} · %{customdata[1]} ใบ<extra></extra>' },
  )], { xaxis: { ticksuffix: '%', automargin: true }, yaxis: { automargin: true },
    margin: { l: 180, r: 24, t: 8, b: 24 } });

  const marketPeriod = row => time(Number(row.month_key));
  await Promise.all([q1, q2, q3, q4, q5, q6,
    market('Q7', data.Q7.filter(marketPeriod), [['uk_sales_yoy_pct', 'ยอดสุทธิ UK'], ['ons_j596_yoy_pct', 'ONS J596']]),
    market('Q8', data.Q8.filter(marketPeriod), [['nominal_yoy_pct', 'ราคาปัจจุบัน'], ['real_yoy_pct', 'หลังปรับ HICP']]),
  ]);
  document.body.dataset.ready = 'true';
}

reset();
byId('reset').addEventListener('click', () => { reset(); render(); });
filters.addEventListener('submit', event => event.preventDefault());
filters.addEventListener('change', render);
render();
