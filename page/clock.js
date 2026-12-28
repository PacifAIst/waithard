// Ticks sixty times per second, also while nobody looks at the page. Browsers slow down the clocks of hidden pages, but
// not those of workers. A match for two must go on then.
setInterval(() => postMessage(0), 1000 / 60);
