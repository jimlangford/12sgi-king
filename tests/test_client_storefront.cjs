"use strict";
// Run with: node --test tests/test_client_storefront.cjs
// Civic Member and Council Pro became free on 2026-12-10 and their store pages were taken down.
// The Join page must not link to those pages, and the product ids must stay for earlier orders.
const assert = require("node:assert/strict");
const test = require("node:test");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const ROOT = path.join(__dirname, "..");
const SCRIPT = fs.readFileSync(path.join(ROOT, "client_storefront.js"), "utf8");
const catalogFile = () => JSON.parse(fs.readFileSync(path.join(ROOT, "client_offerings.json"), "utf8"));

class Element {
  constructor(tag) {
    Object.assign(this, {tag, children: [], className: "", dataset: {}, attributes: {}, listeners: {}, hidden: false, text: ""});
  }
  set textContent(value) { this.children = []; this.text = String(value); }
  get textContent() { return this.text + this.children.map(child => child.textContent ?? child).join(""); }
  set value(value) { this.chosen = String(value); }
  get value() { return this.chosen ?? this.children[0]?.value ?? ""; }
  append(...items) { for (const item of items) { if (item instanceof Element) item.parent = this; this.children.push(item); } }
  add(item) { this.append(item); }
  after(...items) { for (const item of items) item.parent = this.parent; this.parent.children.splice(this.parent.children.indexOf(this) + 1, 0, ...items); }
  replaceChildren(...items) { this.children = []; this.append(...items); }
  setAttribute(name, value) { this.attributes[name] = value; }
  addEventListener(type, listener) { this.listeners[type] = listener; }
  find(tag) {
    return this.children.filter(child => child instanceof Element && !child.hidden)
      .flatMap(child => [...(child.tag === tag ? [child] : []), ...child.find(tag)]);
  }
}

async function openJoin({catalog = catalogFile(), prices = null, query = ""} = {}) {
  const panel = new Element("div");
  const byId = {};
  for (const id of ["start-offer", "first-task", "start-workspace", "catalog", "filters", "catalog-status"]) {
    byId[id] = new Element(id === "start-offer" ? "select" : id === "start-workspace" ? "a" : "div");
    panel.append(byId[id]);
  }
  const option = (text, value) => Object.assign(new Element("option"), {text, value});
  byId["start-offer"].add(option("Select an offering", ""));
  vm.runInNewContext(SCRIPT, {
    document: {getElementById: id => byId[id] ?? null, createElement: tag => new Element(tag), createTextNode: text => text},
    location: {href: "https://12sgi.com/join.html" + query, search: query},
    Option: function (text, value) { return option(text, value); },
    fetch: async url => {
      const body = String(url).endsWith("client_prices.json") ? prices : catalog;
      return {ok: body !== null, json: async () => JSON.parse(JSON.stringify(body))};
    },
    AbortSignal, URL, URLSearchParams,
  });
  await new Promise(resolve => setTimeout(resolve, 20));
  const cards = Object.fromEntries(byId.catalog.children.filter(child => child.tag === "article")
    .map(card => [card.find("h3")[0].textContent, card]));
  return {byId, cards, panel};
}

const links = element => element.find("a").map(link => link.href);

test("the catalog keeps every product id used to match earlier orders", () => {
  const ids = Object.fromEntries(catalogFile().offers.map(offer => [offer.id, offer.plans.map(plan => plan.id)]));
  assert.deepEqual(ids, {civic: [477, 476], council: [481, 480], grants: [483, 484]});
});

test("free offerings show how to start and never link to a store product", async () => {
  const {cards, byId} = await openJoin();
  assert.deepEqual(Object.keys(cards), ["Civic Member", "Council Pro", "Grant Writing"]);
  for (const [title, label, href] of [
    ["Civic Member", "Start free", "https://elementlotus.com/members/"],
    ["Council Pro", "Ask for access", "https://elementlotus.com/contact/"],
  ]) {
    const card = cards[title];
    assert.ok(!links(card).some(link => link.includes("/product/")), title + " links to a store product");
    assert.equal(card.find("select").length, 0, title + " still offers a pass to buy");
    const button = card.find("a").find(link => link.className.includes("primary"));
    assert.equal(button.textContent, label);
    assert.equal(button.href, href);
    assert.match(card.find("p").find(line => line.className === "price").textContent, /^Free/);
  }
  assert.ok(byId["start-offer"].children.some(item => item.value === "civic"), "Civic setup stays reachable");
});

test("paid offerings keep their store links and live prices", async () => {
  const prices = {fetched_at: new Date().toISOString(),
    products: [{id: 483, price: "$750.00", is_purchasable: true, is_in_stock: true}, {id: 484, price: "$495.00", is_purchasable: true, is_in_stock: true}]};
  const {cards, byId} = await openJoin({prices});
  const grants = cards["Grant Writing"];
  const buy = grants.find("a").find(link => link.className.includes("primary"));
  const price = grants.find("p").find(line => line.className === "price");
  assert.equal(buy.href, "https://elementlotus.com/product/grant-writing-single/");
  assert.equal(price.textContent, "$750.00");
  const plan = grants.find("select")[0];
  plan.value = "484";
  plan.listeners.change();
  assert.equal(buy.href, "https://elementlotus.com/product/grant-writing-monthly/");
  assert.equal(price.textContent, "$495.00");
  assert.match(byId["catalog-status"].textContent, /^Store prices checked /);
});

test("the start panel sends new people to the free door and earlier buyers to setup", async () => {
  const {byId, panel} = await openJoin({query: "?offer=civic"});
  assert.equal(byId["start-workspace"].textContent, "Start free");
  assert.equal(byId["start-workspace"].href, "https://elementlotus.com/members/");
  const setup = "https://king.elementlotus.com/king/start-client?offer=civic";
  assert.ok(links(panel).includes(setup), "an earlier buyer can still open setup");
  byId["start-offer"].value = "grants";
  byId["start-offer"].listeners.change();
  assert.equal(byId["start-workspace"].href, "https://king.elementlotus.com/king/start-client?offer=grants");
  assert.equal(byId["start-workspace"].textContent, "Open Grant Writing setup");
  assert.ok(!links(panel).includes(setup));
});

test("a catalog with a bad free link or a paid offering without plans is refused", async () => {
  for (const spoil of [
    offers => { offers[0].free.href = "https://example.com/"; },
    offers => { offers[0].free.label = ""; },
    offers => { offers[2].plans = []; },
    offers => { offers[2].plans[0].url = "https://example.com/product/x/"; },
  ]) {
    const catalog = catalogFile();
    spoil(catalog.offers);
    const {cards, byId} = await openJoin({catalog});
    assert.equal(Object.keys(cards).length, 0);
    assert.match(byId["catalog-status"].textContent, /Open the store/);
  }
});
