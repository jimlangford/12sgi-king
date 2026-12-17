(() => {
  'use strict';
  const STORE = 'https://elementlotus.com';
  const KING = 'https://king.elementlotus.com';
  const get = id => document.getElementById(id);
  const select = get('start-offer');
  const controls = new Map();
  const earlier = node('p', 'Ordered earlier? ', 'muted');
  const earlierSetup = node('a');
  let offers = [];

  function node(tag, text, className) {
    const element = document.createElement(tag);
    if (text !== undefined) element.textContent = text;
    if (className) element.className = className;
    return element;
  }

  function httpsURL(link) {
    const url = new URL(link);
    if (url.protocol !== 'https:' || url.username || url.password) throw new Error('Invalid catalog link');
    return url;
  }

  function anchor(label, href, className) {
    const link = node('a', label, className);
    link.href = httpsURL(href).href;
    return link;
  }

  async function read(url) {
    const response = await fetch(url, {signal: AbortSignal.timeout(7000), cache: 'no-store'});
    if (!response.ok) throw new Error('Catalog unavailable');
    return response.json();
  }

  function validate(data) {
    if (data.schema !== 'client-offerings-v1' || !Array.isArray(data.offers)) throw new Error('Invalid catalog');
    for (const offer of data.offers) {
      if (!/^[a-z][a-z-]*$/.test(offer.id) || !Array.isArray(offer.plans) || !Array.isArray(offer.modules)) throw new Error('Invalid offer');
      if (!offer.free && !offer.plans.length) throw new Error('Paid offer without a plan');
      if (offer.free && (!offer.free.label || !offer.free.price || httpsURL(offer.free.href).origin !== STORE)) throw new Error('Invalid free offer');
      httpsURL(offer.demo.href);
      if (!offer.guides?.length || offer.guides.some(guide => !/^[a-z][a-z-]*$/.test(guide.key))) throw new Error('Missing module guide');
      for (const plan of offer.plans) {
        if (!Number.isInteger(plan.id)) throw new Error('Invalid store product');
        // A free offer keeps its old product ids so earlier orders still match. They are never shown or linked.
        if (offer.free) continue;
        const url = httpsURL(plan.url);
        if (url.origin !== STORE || !url.pathname.startsWith('/product/')) throw new Error('Invalid store product');
      }
    }
    return data.offers;
  }

  function updateStart() {
    const offer = offers.find(item => item.id === select.value);
    const first = get('first-task');
    const action = get('start-workspace');
    const setup = offer ? KING + '/king/start-client?offer=' + encodeURIComponent(offer.id) : KING + '/king/account';
    const setupLabel = offer ? 'Open ' + offer.title + ' setup' : 'Open account sign-in';
    first.textContent = offer ? offer.first_task : 'Choose your offering to see the first task.';
    // The setup page asks for a matching order, so a new person starts at the free link instead.
    action.href = offer?.free ? offer.free.href : setup;
    action.textContent = offer?.free ? offer.free.label : setupLabel;
    earlierSetup.href = setup;
    earlierSetup.textContent = setupLabel;
    earlier.hidden = !offer?.free;
  }

  function changePlan(control, live) {
    const plan = control.offer.plans.find(item => String(item.id) === control.select.value);
    const product = live.get(plan.id);
    control.buy.href = plan.url;
    control.buy.textContent = product?.is_purchasable === false || product?.is_in_stock === false ? 'Check store availability' : 'View product and buy';
    control.price.textContent = product?.price || 'Price at the store';
  }

  function card(offer, live) {
    const article = node('article');
    article.dataset.category = offer.category;
    const modules = node('ul');
    for (const label of offer.modules) modules.append(node('li', label));
    const guides = node('details', undefined, 'guide-list');
    const guideLinks = node('ul');
    for (const guide of offer.guides) {
      const item = node('li');
      item.append(anchor(guide.label, KING + '/king/manual#guide-' + guide.key));
      guideLinks.append(item);
    }
    guides.append(node('summary', 'Module walkthroughs'), guideLinks);
    const started = node('a', 'Setup guide');
    started.href = '#start';
    started.addEventListener('click', () => { select.value = offer.id; updateStart(); });
    const actions = node('div', undefined, 'actions');
    article.append(node('p', offer.category, 'group'), node('h3', offer.title), node('p', offer.summary, 'muted'), modules,
      anchor(offer.demo.label, offer.demo.href), guides);
    if (offer.free) {
      actions.append(anchor(offer.free.label, offer.free.href, 'button primary'), started);
      article.append(node('p', offer.free.price, 'price'), actions);
      return article;
    }
    const plan = node('select', undefined, 'plan');
    plan.id = 'plan-' + offer.id;
    const label = node('label', 'Pass or package');
    label.htmlFor = plan.id;
    for (const product of offer.plans) plan.add(new Option(product.label, product.id));
    const price = node('p', undefined, 'price');
    price.setAttribute('aria-live', 'polite');
    const buy = anchor('View product and buy', offer.plans[0].url, 'button primary');
    actions.append(buy, started);
    article.append(label, plan, price, actions);
    const control = {offer, select:plan, price, buy};
    controls.set(offer.id, control);
    plan.addEventListener('change', () => changePlan(control, live));
    changePlan(control, live);
    return article;
  }

  function renderCatalog(live) {
    const catalog = get('catalog');
    const filters = get('filters');
    catalog.replaceChildren(...offers.map(offer => card(offer, live)));
    filters.replaceChildren();
    for (const category of ['All offerings', ...new Set(offers.map(offer => offer.category))]) {
      const button = node('button', category, 'control');
      button.type = 'button';
      button.setAttribute('aria-pressed', String(category === 'All offerings'));
      button.addEventListener('click', () => {
        for (const control of filters.children) control.setAttribute('aria-pressed', String(control === button));
        for (const item of catalog.children) item.hidden = category !== 'All offerings' && item.dataset.category !== category;
      });
      filters.append(button);
    }
    for (const offer of offers) select.add(new Option(offer.title, offer.id));
    const requested = new URLSearchParams(location.search).get('offer');
    if (offers.some(offer => offer.id === requested)) select.value = requested;
    updateStart();
  }

  earlier.append(earlierSetup);
  earlier.hidden = true;
  get('start-workspace').after(earlier);
  select.addEventListener('change', updateStart);
  const products = new Map();
  const status = get('catalog-status');
  const snapshotRead = read(new URL('client_prices.json', location.href)).catch(() => null);
  read(new URL('client_offerings.json', location.href)).then(async data => {
    offers = validate(data);
    renderCatalog(products);
    status.textContent = 'Open the store for current prices and availability.';
    const snapshot = await snapshotRead;
    const checked = Date.parse(snapshot?.fetched_at);
    if (!Number.isFinite(checked) || Date.now() - checked > 24 * 60 * 60 * 1000 || checked > Date.now() + 60_000
        || !Array.isArray(snapshot.products)) return;
    for (const product of snapshot.products) {
      if (Number.isInteger(product?.id) && typeof product.price === 'string' && product.price.length <= 24) {
        products.set(product.id, product);
      }
    }
    for (const control of controls.values()) changePlan(control, products);
    if (offers.every(offer => offer.free || offer.plans.every(plan => products.get(plan.id)?.price))) {
      const date = new Date(checked).toLocaleDateString(undefined, {dateStyle: 'medium'});
      status.textContent = 'Store prices checked ' + date + '. Confirm the total in the store.';
    }
  }).catch(() => {
    status.textContent = 'Open the store to view current offerings.';
  });
})();
