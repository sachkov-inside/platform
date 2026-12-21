// @ts-check
import { courseReferenceFacts } from "../../../../scenarios/course-references.mjs";
import {
  readingProduct,
  navigationReadingTopic,
} from "../../../../scenarios/reading.mjs";
import { readingHttpMaterials } from "../../../../scenarios/reading-http.mjs";
import {
  productReaderStateRoute,
  readerProgrammeHoldRoute,
  waitReaderProgrammeResponse,
  holdReaderOptionalResponses,
  readerOptionalResponseState,
  waitReaderOptionalResponse,
} from "./product-reader-state-backend.mjs";
/**
 * Подставной backend для проверок переходов на production-сборке (#670).
 *
 * Отдаёт один синтетический продукт с бесплатными и платными уроками в форме настоящего контракта
 * Nest. Ведёт счёт запросов и помнит, какие из них пришли с токеном: проверки читают это через
 * `/__requests`. `POST /__control` задаёт задержку ответа, чтобы скелет успевал показаться, и сбой
 * зависимости, чтобы проверить повтор после восстановления.
 */
import { createServer } from "node:http";
import { randomUUID } from "node:crypto";
import { deflateSync } from "node:zlib";
import { z } from "zod";

import { browserTestPorts } from "../support/browser-test-ports.mjs";
import { performanceProductPage } from "./course-payload.fixtures.mjs";
import { taskSubmissionsRoute } from "./task-submissions-backend.mjs";
import { contentCollectionsRoute } from "./content-collections-backend.mjs";
import { productSaleRoute } from "./product-sale-backend.mjs";
import {
  holdNavigationTasks,
  navigationTaskRoute,
  waitNavigationTask,
} from "./task-navigation.fixtures.mjs";
import { productTaskHistoryRoute } from "./product-task-history-backend.mjs";
import { readerSaleAvailabilityRoute } from "./reader-sale-availability-backend.mjs";
import { tableNamesRoute } from "./table-names-backend.mjs";
import { glossaryLifetimeRoute } from "./glossary-lifetime-backend.mjs";
import { dataLoadingMetricsRoute } from "./data-loading-metrics-backend.mjs";
import { authoringMaterialsRoute } from "./authoring-materials-backend.mjs";
import { authoringSearchRoute } from "./authoring-search-backend.mjs";
import { salesPaymentsRoute } from "./sales-payments-backend.mjs";
import { peopleRoute } from "./people-backend.mjs";
import { productLearnersRoute } from "./product-learners-backend.mjs";
import { salesCatalogRoute } from "./sales-catalog-backend.mjs";
import { authoringOverviewRoute } from "./authoring-overview-backend.mjs";
import { learningScenarioRoute } from "./learning-scenario-backend.mjs";
import { commerceScenarioRoute } from "./commerce-scenario-backend.mjs";
import { exerciseOwnerRoute } from "./exercise-owner-backend.mjs";
import { accountAccessRoute } from "./account-access-backend.mjs";

// Request bodies the checks send to the double; a malformed body fails the request.
const controlSchema = z
  .object({
    delayMs: z.unknown(),
    unavailable: z.unknown(),
    returnPurchaseReady: z.boolean(),
  })
  .partial()
  .passthrough();
const homePinSchema = z
  .object({ expectedVersion: z.number(), productId: z.unknown() })
  .passthrough();

// Порт задаёт `playwright.navigation.config.ts`; при отдельном запуске сервер берёт свободный.
const [port] = browserTestPorts(["FAKE_BACKEND_PORT"]).map(Number);
const productId = "11111111-1111-4111-8111-111111111111";
const productSlug = "navigation-proof";
const offerId = "66666666-6666-4666-8666-666666666601";
const publicPrice = {
  product: { id: productId, name: "Проверочный продукт", priceRevision: 1 },
  supportMonths: 3,
  currency: "RUB",
  firstPriceKopecks: 990_000,
  offer: {
    archived: false,
    benefitPeriods: [{ capability: `product:${productId}`, months: null }],
    benefits: [`product:${productId}`],
    id: offerId,
    name: "Проверочный продукт",
    published: true,
    revision: 1,
  },
  paymentOption: {
    archived: false,
    id: "66666666-6666-4666-8666-666666666602",
    mode: "one_time",
    months: 1,
    offerId,
    priceKopecks: 990_000,
    revision: 1,
  },
  promotion: null,
  renewalPriceKopecks: 990_000,
  timezone: "Europe/Moscow",
};
const topic = navigationReadingTopic;
const format = { id: "guide", name: "Гайд", slug: "guide" };
export const protectedBodyMarker = "ЗАКРЫТОЕ-ТЕЛО-УРОКА";

/** Второй продукт: его покупка лежит в общем каталоге рядом с первым. */
const secondProductId = "11111111-1111-4111-8111-111111111112";
const secondProductSlug = "navigation-second";
/**
 * Третий продукт с обложкой — для проверки LCP первого экрана (#692). Его нет ни на Главной, ни в
 * других продуктах, поэтому обложка не добавляет запросов остальным проверкам.
 */
const coverProductId = "11111111-1111-4111-8111-111111111113";
const coverProductSlug = "navigation-cover";
const coverId = "77777777-7777-4777-8777-777777777701";
const cover = {
  coverId,
  renditions: [
    { height: 360, width: 640 },
    { height: 720, width: 1280 },
  ],
};
/**
 * @typedef {{
 *   cover: typeof cover | null;
 *   id: string;
 *   name: string;
 *   slug: string;
 * }} Product
 * @typedef {(typeof lessons)[number]} Lesson
 * @typedef {{ status: number; value: unknown; contentType?: undefined }} JsonResult
 * @typedef {{ status: number; value: Buffer; contentType: string; headers?: Record<string, string> }} BinaryResult
 */

const archivedProductSlug = "navigation-archive";
/** @type {[Product, Product, Product, Product]} */
const products = [
  {
    cover: null,
    id: productId,
    name: "Проверочный продукт",
    slug: productSlug,
  },
  {
    cover: null,
    id: secondProductId,
    name: "Второй продукт",
    slug: secondProductSlug,
  },
  {
    cover,
    id: coverProductId,
    name: "Продукт с обложкой",
    slug: coverProductSlug,
  },
  {
    cover: null,
    id: "11111111-1111-4111-8111-111111111114",
    name: "Архивный продукт",
    slug: archivedProductSlug,
  },
];

/** Изолированный состав #1292 не меняет данные прежних navigation scenarios. */
const performanceProduct = { cover: null, ...readingProduct };

const lessons = [
  {
    n: 1,
    access: "free",
    product: products[0],
    title: "Первый бесплатный урок",
  },
  {
    n: 2,
    access: "free",
    product: products[0],
    title: "Второй бесплатный урок",
  },
  {
    n: 3,
    access: "closed",
    product: products[0],
    title: "Первый платный урок",
  },
  {
    n: 4,
    access: "closed",
    product: products[0],
    title: "Второй платный урок",
  },
  {
    n: 5,
    access: "free",
    product: products[1],
    title: "Первый урок второго продукта",
  },
  {
    n: 6,
    access: "free",
    product: products[1],
    title: "Второй урок второго продукта",
  },
  {
    n: 7,
    access: "closed",
    product: products[3],
    title: "Урок архивного продукта",
  },
].map(({ n, access, product, title }) => ({
  access,
  contentVersion: 1,
  cover: null,
  difficulty: "basic",
  format,
  materialId: `33333333-3333-4333-8333-33333333330${String(n)}`,
  outcomes: ["Понимать, как устроен переход между страницами"],
  primaryVideoId: null,
  publishedAt: `2026-09-0${String(n)}T09:00:00.000Z`,
  productMemberships: [
    {
      ordinal: n,
      product: { id: product.id, name: product.name, slug: product.slug },
      stepGroup: null,
    },
  ],
  slug: `navigation-lesson-${String(n)}`,
  summary: `Короткое описание урока ${String(n)} для проверки переходов.`,
  tags: [],
  title,
  topic,
}));
const performanceTemplate = (() => {
  const template = lessons[0];
  if (template === undefined) throw new Error("Missing lesson template");
  return template;
})();
/** @typedef {{ scope: string; product: Product; lessons: Lesson[]; opens: Map<string, number>; commands: Set<string>; personalRead: PromiseWithResolvers<void> | null; nextMaterialRead: PromiseWithResolvers<void> | null; linear: boolean; programmeReveal: boolean }} ReaderTitleFixture */
/** @type {Map<string, ReaderTitleFixture>} */
const readerTitleFixtures = new Map();

/**
 * Every allocation owns its data and a fresh shared-cache namespace. A linear Product has no
 * chapters, so its Reader keeps the return actions without the course frame. The programme-reveal
 * Product has no chapters either: only a programme without chapters reveals its lessons in batches;
 * a chaptered one shows them in chapter windows.
 * @param {boolean} linear
 * @param {boolean} programmeReveal
 */
function createReaderTitleFixture(linear, programmeReveal) {
  const scope = randomUUID();
  const product = {
    cover: null,
    id: scope,
    name: programmeReveal
      ? "Синтетическая программа наблюдения"
      : "Курс заголовков",
    slug: `reader-title-${scope}`,
  };
  const lessons = Array.from(
    { length: programmeReveal ? 120 : 2 },
    (_, index) => index + 1,
  ).map((ordinal) => ({
    ...performanceTemplate,
    access: programmeReveal ? "free" : "closed",
    productMemberships: [
      {
        ordinal,
        product: { id: product.id, name: product.name, slug: product.slug },
        stepGroup: null,
      },
    ],
    materialId: randomUUID(),
    slug: `${product.slug}-${String(ordinal)}`,
    title: programmeReveal
      ? `Синтетический урок ${String(ordinal)}: как проверить владение наблюдением и возврат к программе, сохранив порядок материалов, положение читателя и границы каждой следующей порции`
      : ordinal === 1
        ? "Первый заголовок читателя"
        : "Второй заголовок читателя",
  }));
  /** @type {ReaderTitleFixture} */
  const fixture = {
    scope,
    product,
    lessons,
    opens: new Map(),
    commands: new Set(),
    personalRead: null,
    nextMaterialRead: null,
    linear,
    programmeReveal,
  };
  readerTitleFixtures.set(scope, fixture);
  return fixture;
}
const readerTitleProducts = () =>
  [...readerTitleFixtures.values()].map(({ product }) => product);
const readerTitleLessons = () =>
  [...readerTitleFixtures.values()].flatMap(({ lessons }) => lessons);
/** @param {string} key */
function findReaderTitleLesson(key) {
  for (const fixture of readerTitleFixtures.values()) {
    const lesson = fixture.lessons.find(
      ({ materialId, slug }) => materialId === key || slug === key,
    );
    if (lesson !== undefined) return { fixture, lesson };
  }
  return undefined;
}

const performanceLessons = readingHttpMaterials("open-course");

const referenceProduct = {
  ...performanceProduct,
  id: "11111111-1111-4111-8111-111111111116",
  name: "Курс со справочными документами",
  slug: "reference-course",
};
const referenceLessons = [
  ...Array.from({ length: 9 }, (_, index) => ({
    slug: `reference-lesson-${String(index + 1)}`,
    title: `Урок ${String(index + 1)}`,
  })),
  courseReferenceFacts.project,
  courseReferenceFacts.brief,
  ...Array.from({ length: 4 }, (_, index) => ({
    slug: `reference-extra-${String(index + 1)}`,
    title: `Дополнение ${String(index + 1)}`,
  })),
].map((item, index) => ({
  ...performanceTemplate,
  ...item,
  materialId: `33333333-3333-4333-8333-${String(index + 801).padStart(12, "0")}`,
  productMemberships: [
    {
      ordinal: index + 1,
      product: {
        id: referenceProduct.id,
        name: referenceProduct.name,
        slug: referenceProduct.slug,
      },
      stepGroup: null,
    },
  ],
}));
/** @param {Product} product */
const lessonsOf = (product) =>
  product.slug === performanceProduct.slug
    ? performanceLessons
    : product.slug === referenceProduct.slug
      ? referenceLessons
      : [...lessons, ...readerTitleLessons()].filter(
          (lesson) => lesson.productMemberships[0]?.product.id === product.id,
        );

/**
 * @type {{
 *   delayMs: number;
 *   requests: { authorized: boolean; method: string | undefined; path: string }[];
 *   unavailable: boolean;
 *   returnPurchaseReady: boolean;
 * }}
 */
const state = {
  delayMs: 0,
  requests: [],
  unavailable: false,
  returnPurchaseReady: false,
};
/** @type {Promise<void> | undefined} */
let practiceGate;
/** @type {(() => void) | undefined} */
let releasePractice;
let practiceHeld = false;
let practiceUnavailable = false;
let coexistingPracticeTask = false;

/**
 * @param {Lesson} lesson
 * @param {boolean} entitled
 */
function projection(lesson, entitled) {
  return {
    ...lesson,
    availability: lesson.access === "free" || entitled ? "available" : "locked",
  };
}

/**
 * @param {Lesson} lesson
 * @param {boolean} entitled
 */
function body(lesson, entitled) {
  const paragraphs = Array.from({ length: 12 }, (_, index) => ({
    kind: "paragraph",
    content: [
      {
        kind: "text",
        marks: [],
        text: `${entitled ? protectedBodyMarker : "Открытый текст"} · ${lesson.title} · абзац ${String(index + 1)}. Текст нужен, чтобы страница была выше экрана и подвал не поднимался к скелету.`,
      },
    ],
  }));
  // Текст урока ссылается на другие шаги программы, справочный документ курса и свой раздел.
  /** @type {import("@inside/material-blocks").RenderedBlock[]} */
  const crossLinks =
    lesson.slug === "reference-lesson-5"
      ? [
          {
            kind: "paragraph",
            content: [
              {
                kind: "text",
                text: "Сразу к уроку 7",
                marks: [
                  {
                    kind: "link",
                    href: "/materials/reference-lesson-7#раздел-урока",
                  },
                ],
              },
              { kind: "text", text: " и ", marks: [] },
              {
                kind: "text",
                text: "проект из текста",
                marks: [
                  {
                    kind: "link",
                    href: `/materials/${courseReferenceFacts.project.slug}`,
                  },
                ],
              },
              { kind: "text", text: ", ", marks: [] },
              {
                kind: "text",
                text: "момент урока 6",
                marks: [
                  { kind: "link", href: "/materials/reference-lesson-6#t=90" },
                ],
              },
              { kind: "text", text: ", ", marks: [] },
              {
                kind: "text",
                text: "раздел этого урока",
                marks: [
                  {
                    kind: "link",
                    href: "/materials/reference-lesson-5#раздел-урока",
                  },
                ],
              },
            ],
          },
        ]
      : // Справочный документ курса ссылается на шаг программы.
        lesson.slug === courseReferenceFacts.project.slug
        ? [
            {
              kind: "paragraph",
              content: [
                {
                  kind: "text",
                  text: "урок 7 из описания",
                  marks: [
                    { kind: "link", href: "/materials/reference-lesson-7" },
                  ],
                },
              ],
            },
          ]
        : [];
  return {
    schemaVersion: 1,
    blocks: [
      {
        kind: "heading",
        level: 2,
        content: [{ kind: "text", marks: [], text: "Раздел урока" }],
      },
      ...crossLinks,
      ...paragraphs,
    ],
  };
}

/** @param {boolean} source @param {boolean} [chromeCollision] @returns {import("@inside/material-blocks").RenderedMaterialBody} */
function anchorBody(source, chromeCollision = false) {
  /** @type {import("@inside/material-blocks").RenderedBlock[]} */
  const destination = [
    ...Array.from({ length: 16 }, () =>
      anchorParagraph("Текст до раздела. ".repeat(15)),
    ),
    {
      kind: "heading",
      level: 2,
      content: [
        {
          kind: "text",
          text: chromeCollision ? "Content" : "Как спроектировать один этап?",
          marks: [{ kind: "code" }],
        },
      ],
    },
    ...Array.from({ length: 16 }, () =>
      anchorParagraph("Текст после раздела. ".repeat(15)),
    ),
  ];
  const target = source ? "/materials/navigation-anchor-target" : "";
  // После раздела, чтобы не сдвигать старые якоря по номеру блока: ссылка главы видео.
  /** @type {import("@inside/material-blocks").RenderedBlock[]} */
  const videoMoments = source
    ? []
    : [
        {
          kind: "paragraph",
          content: [
            {
              kind: "text",
              text: "Момент видео",
              marks: [{ kind: "link", href: "#t=90" }],
            },
          ],
        },
      ];
  return {
    schemaVersion: 1,
    blocks: [
      {
        kind: "paragraph",
        content: [
          {
            kind: "text",
            text: "grill-with-docs",
            marks: [
              {
                kind: "link",
                href: `${target}#${chromeCollision ? "content" : "как-спроектировать-один-этап"}`,
              },
            ],
          },
        ],
      },
      {
        kind: "paragraph",
        content: [
          {
            kind: "text",
            text: "Нет раздела",
            marks: [{ kind: "link", href: `${target}#нет-раздела` }],
          },
        ],
      },
      ...(source ? [] : destination),
      ...videoMoments,
    ],
  };
}

/** @param {string} text @returns {import("@inside/material-blocks").RenderedBlock} */
function anchorParagraph(text) {
  return { kind: "paragraph", content: [{ kind: "text", text, marks: [] }] };
}

/** @param {Lesson} lesson */
function readerProjection(lesson) {
  const { availability: _availability, ...rest } = projection(lesson, false);
  const { productMemberships, ...base } = rest;
  return {
    ...base,
    productMemberships: productMemberships.map(({ ordinal, product }) => ({
      ordinal,
      product,
    })),
  };
}

/** @param {boolean} entitled */
function collection(entitled) {
  const [product] = products;
  return {
    count: lessonsOf(product).length,
    cover: null,
    id: product.id,
    name: product.name,
    previewItems: lessonsOf(product)
      .slice(0, 3)
      .map((lesson) => projection(lesson, entitled)),
    slug: product.slug,
    summary: "Синтетический продукт для проверки мгновенных переходов.",
  };
}

/**
 * @param {string | undefined} method
 * @param {URL} url
 * @param {boolean} entitled
 * @returns {JsonResult | BinaryResult | undefined}
 */
function route(method, url, entitled) {
  const learning = learningScenarioRoute(method, url, entitled);
  if (learning !== undefined) return learning;
  const taskNavigation = navigationTaskRoute(url, entitled);
  if (taskNavigation !== undefined) return taskNavigation;
  const path = url.pathname;
  if (method !== "GET") return undefined;
  if (
    path === "/library/products/navigation-saved-tasks" ||
    path === "/library/products/navigation-saved-tasks-failing"
  ) {
    if (entitled && path.endsWith("-failing"))
      return { status: 500, value: { code: "test_private_programme_failure" } };
    const lesson = lessons[0];
    if (lesson === undefined) throw new Error("Missing free lesson fixture");
    return json({
      kind: "product",
      hasNext: false,
      relatedProduct: [],
      topics: [],
      reference: {
        ...products[0],
        slug: path.split("/").at(-1),
        introduction: null,
        summary: "Saved Task sidebar regression",
      },
      items: [projection(lesson, entitled)],
      chapters: [
        {
          id: "44444444-4444-4444-8444-444444444417",
          name: "Сохранённые сдачи",
          summary: "",
          materialIds: [lesson.materialId],
          tasks: [
            {
              code: "saved-sidebar-task",
              title: "Сохранённое задание",
              access: "free",
              availability: "available",
              afterMaterialId: null,
              lastSubmittedAt: entitled ? "2026-10-14T09:00:00.000Z" : null,
            },
          ],
        },
      ],
    });
  }
  if (path === "/library/home") {
    return json({
      guides: lessonsOf(products[0]).map((lesson) =>
        projection(lesson, entitled),
      ),
      membership: { kind: entitled ? "active" : "unknown" },
      notes: [],
      // Закреплённый продукт приходит с оформлением и подписями карточки (#671).
      pinnedProduct: {
        ...collection(entitled),
        presentation: "default",
        card: {
          action: "Открыть продукт",
          eyebrow: "Продукт",
          subtitle: "Синтетический продукт проверок.",
        },
      },
      playlists: [collection(entitled)],
      topics: [
        {
          count: lessonsOf(products[0]).length,
          cover: null,
          id: topic.id,
          name: topic.name,
          previewItems: [],
          slug: topic.slug,
          summary: "",
        },
      ],
      videos: [],
    });
  }
  if (path === "/library/materials") {
    return json({
      facets: {
        formats: [],
        products: products
          .filter((item) => item.slug !== archivedProductSlug)
          .map((item) => ({
            id: item.id,
            name: item.name,
            slug: item.slug,
            cover: item.cover,
            count: lessonsOf(item).length,
            previewItems: [],
            summary: "Синтетический продукт проверок.",
          })),
        topics: [],
      },
      items: lessonsOf(products[0]).map((lesson) =>
        projection(lesson, entitled),
      ),
      nextCursor: null,
      totalCount: lessonsOf(products[0]).length,
    });
  }
  if (path === "/library/products/sale-availability") {
    const parsed = z
      .array(z.uuid().toLowerCase())
      .min(1)
      .max(100)
      .safeParse(url.searchParams.getAll("productId"));
    if (!parsed.success) return json({ code: "invalid_request" }, 400);
    return json({
      items: [...new Set(parsed.data)].map((id) => {
        const product = [...products, performanceProduct].find(
          (candidate) => candidate.id === id,
        );
        if (
          product === undefined ||
          (product.slug === archivedProductSlug && !entitled)
        )
          return { productId: id, sold: false };
        // The thin fixture uses the same offered-price admission as the existing full sale.
        const offersUrl = new URL("/billing/product-prices", url);
        offersUrl.searchParams.set("productId", id);
        const offers = route("GET", offersUrl, entitled);
        if (
          offers === undefined ||
          offers.contentType !== undefined ||
          offers.status !== 200
        )
          throw new Error("Invalid shared navigation offer fixture");
        const offered = z
          .object({ items: z.array(z.unknown()) })
          .parse(offers.value);
        return { productId: id, sold: offered.items.length > 0 };
      }),
    });
  }
  const discovery = /^\/library\/(products|product|topics)\/([^/]+)$/u.exec(
    path,
  );
  if (discovery !== null) {
    const [, kind, slug] = discovery;
    if (kind === "topics") {
      if (slug !== topic.slug) return discoveryNotFound();
      return json({
        chapters: [],
        hasNext: false,
        items: [],
        kind: "topic",
        reference: {
          cover: null,
          id: topic.id,
          introduction: null,
          name: topic.name,
          slug: topic.slug,
          summary: "Тема для проверки переходов.",
        },
        relatedProduct: [],
        topics: [],
      });
    }
    const product =
      slug === performanceProduct.slug
        ? performanceProduct
        : slug === referenceProduct.slug
          ? referenceProduct
          : [...products, ...readerTitleProducts()].find(
              (candidate) => candidate.slug === slug,
            );
    if (
      product === undefined ||
      (product.slug === archivedProductSlug && !entitled)
    )
      return discoveryNotFound();
    const items = lessonsOf(product);
    const chapterItems =
      product.slug === performanceProduct.slug
        ? items.slice(0, 108)
        : product.slug === referenceProduct.slug
          ? items.slice(0, 9)
          : items;
    const half =
      product.slug === referenceProduct.slug
        ? chapterItems.length
        : Math.ceil(chapterItems.length / 2);
    const linear = [...readerTitleFixtures.values()].some(
      (fixture) =>
        (fixture.linear || fixture.programmeReveal) &&
        fixture.product === product,
    );
    return json({
      chapters: [
        {
          id: `44444444-4444-4444-8444-44444444${product.id.slice(-4)}`,
          supplementaryMaterialIds:
            product.slug === referenceProduct.slug
              ? items
                  .filter(
                    (item) =>
                      !chapterItems.some(
                        (step) => step.materialId === item.materialId,
                      ),
                  )
                  .map((item) => item.materialId)
              : [],
          materialIds: chapterItems
            .slice(0, half)
            .map((lesson) => lesson.materialId),
          name: "Начало",
          summary: "Первые уроки.",
        },
        {
          id: `44444444-4444-4444-8445-44444444${product.id.slice(-4)}`,
          materialIds: chapterItems
            .slice(half)
            .map((lesson) => lesson.materialId),
          name: "Продолжение",
          summary: "Следующие уроки.",
          ...(product.slug === productSlug
            ? {
                roadmapStatus: "writing",
                upcomingLessons: [
                  { title: "В работе", state: "writing" },
                  { title: "Новый урок", state: "soon" },
                ],
              }
            : {}),
        },
      ].filter((chapter) => chapter.materialIds.length > 0 && !linear),
      hasNext: false,
      items: items.map((lesson) => projection(lesson, entitled)),
      kind: "product",
      reference: {
        ...(product.slug === performanceProduct.slug
          ? {
              productPage: performanceProductPage,
            }
          : {}),
        cover: product.cover,
        id: product.id,
        introduction: {
          audience: "Тем, кто проверяет переходы.",
          outcome: "Переходы без чужих скелетов.",
          prerequisites: "Ничего.",
          scope: "Несколько уроков.",
        },
        name: product.name,
        slug: product.slug,
        summary: "Синтетический продукт для проверки мгновенных переходов.",
      },
      relatedProduct: [],
      topics: [
        { cover: null, id: topic.id, name: topic.name, slug: topic.slug },
      ],
    });
  }
  const related = /^\/library\/materials\/([^/]+)\/related$/u.exec(path);
  if (related !== null) {
    return json({
      chapters: [],
      hasNext: false,
      items: [],
      kind: "related",
      reference: {
        cover: null,
        id: related[1],
        introduction: null,
        name: "Похожие",
        slug: related[1],
        summary: "",
      },
      relatedProduct: [],
      topics: [],
    });
  }
  const titleRead = findReaderTitleLesson(
    path.startsWith("/materials/") ? path.slice("/materials/".length) : "",
  );
  if (titleRead !== undefined) {
    const { lesson: titleLesson, fixture } = titleRead;
    if (!entitled && !fixture.programmeReveal)
      return json({
        kind: "teaser",
        cacheScope: "private-no-store",
        projection: readerProjection(titleLesson),
        access: { availability: "locked", subscriptionOffered: false },
      });
    const document = body(titleLesson, entitled);
    return json({
      kind: "available",
      cacheScope: "private-no-store",
      glossaryTerms: [],
      lessonTerms: [],
      primaryVideo: null,
      projection: readerProjection(titleLesson),
      body: {
        ...document,
        blocks: [
          {
            kind: "paragraph",
            content: [
              {
                kind: "text",
                marks: [],
                text: `Открытий материала: ${String(fixture.opens.get(titleLesson.materialId) ?? 0)}`,
              },
            ],
          },
          {
            kind: "paragraph",
            content: [
              {
                kind: "text",
                text: "Следующий материал",
                marks: [
                  {
                    kind: "link",
                    href: `/materials/${titleLesson.slug.replace(/-1$/u, "-2")}`,
                  },
                ],
              },
            ],
          },
          ...document.blocks,
        ],
      },
    });
  }
  const material = /^\/materials\/([^/]+)$/u.exec(path);
  if (
    material?.[1] === "navigation-video-fragment" ||
    material?.[1] === "navigation-video-cover"
  ) {
    const template = lessons[0];
    if (template === undefined) throw new Error("Missing Reader template");
    const videoId = "44444444-4444-4444-8444-444444444444";
    return json({
      kind: "available",
      cacheScope: "public",
      glossaryTerms: [],
      lessonTerms: [],
      videoChapters: [
        { start: 0, title: "Start" },
        { start: 3, title: "Early chapter" },
        { start: 261, title: "Later chapter" },
      ],
      primaryVideo: {
        videoId,
        title: "Fragment video",
        state: "ready",
        durationSeconds: 600,
      },
      projection: {
        ...readerProjection({ ...template, slug: material[1] }),
        ...(material[1] === "navigation-video-cover"
          ? {
              cover: {
                coverId: "02000000-0000-4000-8000-000000000011",
                renditions: [{ width: 1280, height: 720 }],
              },
            }
          : {}),
        primaryVideoId: videoId,
      },
      body: body(template, false),
    });
  }
  if (
    material !== null &&
    (material[1] === "navigation-anchor-source" ||
      material[1] === "navigation-anchor-target" ||
      material[1] === "navigation-anchor-content")
  ) {
    const template = lessons[0];
    if (template === undefined) throw new Error("Missing Reader template");
    const source = material[1] === "navigation-anchor-source";
    const chromeCollision = material[1] === "navigation-anchor-content";
    return json({
      kind: "available",
      cacheScope: "public",
      glossaryTerms: [],
      lessonTerms: [],
      primaryVideo: null,
      projection: readerProjection({
        ...template,
        slug: material[1],
        materialId: source
          ? "33333333-3333-4333-8333-333333333311"
          : chromeCollision
            ? "33333333-3333-4333-8333-333333333313"
            : "33333333-3333-4333-8333-333333333312",
        productMemberships: [],
        title: source ? "Ссылки на раздел" : "Целевой материал",
      }),
      body: anchorBody(source, chromeCollision),
    });
  }
  if (material !== null) {
    const lesson = [
      ...lessons,
      ...performanceLessons,
      ...referenceLessons,
    ].find((candidate) => candidate.slug === material[1]);
    if (
      lesson === undefined ||
      (lesson.productMemberships[0]?.product.slug === archivedProductSlug &&
        !entitled)
    ) {
      return json(
        {
          code: "material_not_found",
          status: 404,
          title: "Material not found",
          type: "urn:inside:problem:material_not_found",
        },
        404,
      );
    }
    if (lesson.access === "free" || entitled) {
      return json({
        body: body(lesson, lesson.access !== "free"),
        cacheScope: lesson.access === "free" ? "public" : "private-no-store",
        glossaryTerms: [],
        kind: "available",
        lessonTerms: [],
        primaryVideo: null,
        projection: readerProjection(lesson),
      });
    }
    return json({
      access: { availability: "locked", subscriptionOffered: false },
      cacheScope: "private-no-store",
      kind: "teaser",
      projection: readerProjection(lesson),
    });
  }
  // Вошедший читатель: проверкам хватает того, что аккаунт существует.
  if (path === "/accounts/current") {
    return entitled
      ? json({ account: { accountId: "55555555-5555-4555-8555-555555555501" } })
      : json(
          {
            code: "invalid_proof",
            detail: "Account request could not be completed.",
            status: 401,
            title: "Account verification failed",
            type: "urn:inside:problem:invalid_proof",
          },
          401,
        );
  }
  if (/^\/products\/[^/]+\/artifacts$/u.test(path))
    return json({ artifacts: [] });
  // Артефакты продукта в программе автора: у продуктов набора их нет, панель показывает пустой
  // список, а не сбой чтения.
  if (
    path === "/authoring/product-artifacts" ||
    /^\/authoring\/products\/[^/]+\/artifacts$/u.test(path)
  )
    return json({ artifacts: [] });
  // Продукт продаётся, как в production: у программы с закрытыми уроками есть приглашение к оплате.
  if (/^\/accounts\/current\/billing\/products\/[^/]+\/purchase$/u.test(path))
    return json(null);
  if (path === "/accounts/current/billing")
    return json({
      products: [],
      notices: [],
      access: { grounds: [] },
      payments: [],
    });
  if (path === "/accounts/current/billing/contact")
    return json({ ok: true, contact: null, documents: [] });
  if (path === "/billing/product-prices") {
    const secondPrice = {
      ...publicPrice,
      product: {
        id: secondProductId,
        name: "Второй продукт",
        priceRevision: 1,
      },
      offer: {
        ...publicPrice.offer,
        id: secondProductId,
        name: "Второй продукт",
        benefits: [`product:${secondProductId}`],
        benefitPeriods: [
          { capability: `product:${secondProductId}`, months: null },
        ],
      },
    };
    const selected = url.searchParams.get("productId");
    return json({
      items: [publicPrice, secondPrice].filter(
        (item) => selected === null || item.product.id === selected,
      ),
      nextCursor: null,
    });
  }

  const delivery = /^\/content-covers\/([^/]+)\/(\d+)$/u.exec(path);
  if (delivery !== null) {
    const rendition =
      delivery[1] === coverId
        ? cover.renditions.find(({ width }) => String(width) === delivery[2])
        : undefined;
    return rendition === undefined
      ? json(
          {
            code: "cover_not_found",
            status: 404,
            title: "Cover not found",
            type: "urn:inside:problem:cover_not_found",
          },
          404,
        )
      : image(rendition);
  }
  return undefined;
}

/**
 * Однотонная PNG нужного размера: браузеру важны размер и то, что картинка настоящая.
 *
 * @param {{ height: number; width: number }} size
 * @returns {BinaryResult}
 */
function image({ height, width }) {
  const crcTable = Array.from({ length: 256 }, (_, n) => {
    let c = n;
    for (let k = 0; k < 8; k += 1) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    return c >>> 0;
  });
  /** @param {Buffer} buffer */
  const crc = (buffer) => {
    let c = 0xffffffff;
    // The index is masked to the table's 256 entries.
    for (const byte of buffer)
      c = (crcTable[(c ^ byte) & 0xff] ?? 0) ^ (c >>> 8);
    return (c ^ 0xffffffff) >>> 0;
  };
  /**
   * @param {string} type
   * @param {Buffer} data
   */
  const chunk = (type, data) => {
    const length = Buffer.alloc(4);
    length.writeUInt32BE(data.length);
    const typed = Buffer.concat([Buffer.from(type, "ascii"), data]);
    const checksum = Buffer.alloc(4);
    checksum.writeUInt32BE(crc(typed));
    return Buffer.concat([length, typed, checksum]);
  };
  const header = Buffer.alloc(13);
  header.writeUInt32BE(width, 0);
  header.writeUInt32BE(height, 4);
  header.set([8, 2, 0, 0, 0], 8);
  const row = Buffer.concat([Buffer.from([0]), Buffer.alloc(width * 3, 0x5a)]);
  const pixels = deflateSync(
    Buffer.concat(Array.from({ length: height }, () => row)),
  );
  const png = Buffer.concat([
    Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
    chunk("IHDR", header),
    chunk("IDAT", pixels),
    chunk("IEND", Buffer.alloc(0)),
  ]);
  return { contentType: "image/png", status: 200, value: png };
}

/**
 * @param {unknown} value
 * @param {number} [status]
 * @returns {JsonResult}
 */
function json(value, status = 200) {
  return { status, value };
}

function discoveryNotFound() {
  return json(
    {
      code: "discovery_not_found",
      status: 404,
      title: "Discovery not found",
      type: "urn:inside:problem:discovery_not_found",
    },
    404,
  );
}

/** @type {WeakMap<import("node:http").IncomingMessage, Promise<string>>} */
const requestBodies = new WeakMap();

/**
 * Тело запроса читается один раз: двойники одного пути (`POST /billing/admin`) по очереди
 * смотрят на операцию, и тот, кто её не ведёт, передаёт запрос следующему.
 *
 * @param {import("node:http").IncomingMessage} request
 */
function readBody(request) {
  const known = requestBodies.get(request);
  if (known !== undefined) return known;
  const body = readStream(request);
  requestBodies.set(request, body);
  return body;
}

/** @param {import("node:http").IncomingMessage} request */
async function readStream(request) {
  /** @type {Buffer[]} */
  const chunks = [];
  for await (const chunk of request) {
    // Without an encoding a request stream yields bytes.
    if (!Buffer.isBuffer(chunk)) throw new Error("Request stream yielded text");
    chunks.push(chunk);
  }
  return Buffer.concat(chunks).toString("utf8");
}

const server = createServer(async (request, response) => {
  const url = new URL(request.url ?? "/", `http://127.0.0.1:${String(port)}`);
  /**
   * @param {number} status
   * @param {unknown} value
   */
  const send = (status, value) => {
    response.writeHead(status, {
      "cache-control": "private, no-store",
      "content-type": "application/json",
    });
    response.end(JSON.stringify(value));
  };
  const exerciseOwner = await exerciseOwnerRoute(request, url, readBody);
  if (exerciseOwner !== null)
    return send(exerciseOwner.status, exerciseOwner.value);
  const accountAccess = await accountAccessRoute(request, url);
  if (accountAccess !== null)
    return send(accountAccess.status, accountAccess.value);
  // Вход в админку (#1879): у вошедшего автора двойника есть все права, отказы разделов
  // отвечают двойники самих разделов. Проверка входа не попадает в журнал запросов.
  if (url.pathname === "/accounts/current/permissions") {
    if (request.headers.authorization === undefined)
      send(401, { code: "invalid_proof" });
    else
      send(200, {
        permissions: [
          "materials:manage",
          "communications:manage",
          "billing:manage",
          "platform:admin",
        ],
      });
    return;
  }
  if (url.pathname === "/__task-navigation-hold" && request.method === "POST") {
    const { hold } = z
      .object({ hold: z.boolean() })
      .strict()
      .parse(JSON.parse(await readBody(request)));
    holdNavigationTasks(hold);
    send(200, { hold });
    return;
  }
  if (url.pathname === "/__reader-optional-hold" && request.method === "POST") {
    holdReaderOptionalResponses(
      url.searchParams.get("held") === "true",
      url.searchParams.get("target") ?? "all",
    );
    send(200, readerOptionalResponseState());
    return;
  }
  if (url.pathname === "/__reader-optional-hold" && request.method === "GET") {
    send(200, readerOptionalResponseState());
    return;
  }
  const programmeHold = readerProgrammeHoldRoute(url);
  if (programmeHold !== null) {
    send(200, programmeHold);
    return;
  }
  const readerState = productReaderStateRoute(request, url, {
    baseRoute: route,
  });
  if (readerState !== null) {
    await waitReaderProgrammeResponse(request, url, response);
    await waitReaderOptionalResponse(url, response);
    send(readerState.status, readerState.value);
    return;
  }
  const metrics = await dataLoadingMetricsRoute(request, url, readBody, {
    baseRoute: route,
    reader: () => {
      const template = performanceLessons[0];
      if (template === undefined)
        throw new Error("Missing metrics Reader template");
      return {
        projection: readerProjection(template),
        body: body(template, true),
      };
    },
    image,
  });
  if (metrics !== null) {
    if (metrics.contentType === undefined) send(metrics.status, metrics.value);
    else {
      if (!Buffer.isBuffer(metrics.value))
        throw new Error("Expected image bytes");
      response.writeHead(metrics.status, {
        "cache-control": "private, no-store",
        "content-type": metrics.contentType,
      });
      response.end(metrics.value);
    }
    return;
  }
  const readerFixture = lessons[0];
  if (readerFixture === undefined) throw new Error("Missing reader fixture");
  const glossaryLifetime = glossaryLifetimeRoute(
    request.method,
    url,
    readerProjection(readerFixture),
  );
  if (glossaryLifetime !== null) {
    send(glossaryLifetime.status, glossaryLifetime.value);
    return;
  }
  // #2479: a public, guest-readable four-part lesson for real AppShell hydration.
  if (
    request.method === "GET" &&
    url.pathname === "/materials/initial-fragment-2479"
  ) {
    /** @param {string} text */
    const paragraph = (text) => ({
      kind: "paragraph",
      content: [{ kind: "text", marks: [], text }],
    });
    send(200, {
      kind: "available",
      cacheScope: "public",
      glossaryTerms: [],
      lessonTerms: [],
      primaryVideo: null,
      projection: {
        ...readerProjection(readerFixture),
        materialId: "50002479-0000-4000-8000-000000000001",
        slug: "initial-fragment-2479",
        title: "Пошаговый урок с прямым якорем",
        productMemberships: [],
        access: "free",
      },
      body: {
        schemaVersion: 1,
        blocks: Array.from({ length: 4 }, (_, part) => [
          {
            kind: "heading",
            level: 2,
            content: [
              {
                kind: "text",
                marks: [],
                text: part === 3 ? "Итог" : `Раздел ${String(part + 1)}`,
              },
            ],
          },
          ...Array.from({ length: 22 }, (_, index) =>
            paragraph(
              `Раздел ${String(part + 1)}, абзац ${String(index + 1)}.`,
            ),
          ),
          ...(part === 3
            ? []
            : [
                {
                  kind: "step_break",
                  label: `Открыть часть ${String(part + 2)}`,
                },
              ]),
        ]).flat(),
      },
    });
    return;
  }
  const tableNames = tableNamesRoute(
    request.method,
    url,
    readerProjection(readerFixture),
  );
  if (tableNames !== null) {
    send(tableNames.status, tableNames.value);
    return;
  }
  const readerSale = await readerSaleAvailabilityRoute(
    request,
    url,
    readBody,
    readerProjection(readerFixture),
  );
  if (readerSale !== null) {
    send(readerSale.status, readerSale.value);
    return;
  }
  const ownHistory = await productTaskHistoryRoute(request, url, readBody);
  if (ownHistory !== null) {
    send(ownHistory.status, ownHistory.value);
    return;
  }
  const submissions = await taskSubmissionsRoute(request, url, readBody);
  if (submissions !== null) {
    send(submissions.status, submissions.value);
    return;
  }
  if (url.pathname === "/__requests") {
    if (request.method === "DELETE") state.requests = [];
    send(200, { requests: state.requests });
    return;
  }
  if (
    url.pathname === "/__coexisting-practice-task" &&
    request.method === "POST"
  ) {
    coexistingPracticeTask = url.searchParams.get("enabled") === "true";
    send(200, { enabled: coexistingPracticeTask });
    return;
  }
  if (url.pathname === "/__practice-hold") {
    if (request.method === "POST") {
      const { hold, unavailable = false } = z
        .object({ hold: z.boolean(), unavailable: z.boolean().optional() })
        .strict()
        .parse(JSON.parse(await readBody(request)));
      releasePractice?.();
      practiceUnavailable = unavailable;
      practiceHeld = false;
      practiceGate = hold
        ? new Promise((resolve) => {
            releasePractice = resolve;
          })
        : undefined;
    }
    send(200, { held: practiceHeld });
    return;
  }
  if (url.pathname === "/__control" && request.method === "POST") {
    const control = controlSchema.parse(JSON.parse(await readBody(request)));
    if (typeof control.delayMs === "number") state.delayMs = control.delayMs;
    if (control.returnPurchaseReady !== undefined)
      state.returnPurchaseReady = control.returnPurchaseReady;
    if (typeof control.unavailable === "boolean")
      state.unavailable = control.unavailable;
    send(200, { delayMs: state.delayMs, unavailable: state.unavailable });
    return;
  }
  if (
    url.pathname === "/__reader-title-fixtures" &&
    request.method === "POST"
  ) {
    const fixture = createReaderTitleFixture(
      url.searchParams.get("layout") === "linear",
      url.searchParams.get("layout") === "programme-reveal",
    );
    send(201, {
      scope: fixture.scope,
      productSlug: fixture.product.slug,
      materialSlugs: fixture.lessons.map(({ slug }) => slug),
    });
    return;
  }
  const titleFixtureControl = /^\/__reader-title-fixtures\/([^/]+)$/u.exec(
    url.pathname,
  );
  if (titleFixtureControl !== null && request.method === "DELETE") {
    const scope = z.uuid().parse(titleFixtureControl[1]);
    const fixture = readerTitleFixtures.get(scope);
    fixture?.personalRead?.resolve();
    fixture?.nextMaterialRead?.resolve();
    send(200, { deleted: readerTitleFixtures.delete(scope) });
    return;
  }
  // Удержание личного чтения Reader или программы: общая часть приходит до личной (#1908, #1913).
  const readControl =
    /^\/__reader-title-fixtures\/([^/]+)\/(personal-read-hold|next-material-hold)$/u.exec(
      url.pathname,
    );
  if (readControl !== null && request.method === "POST") {
    const fixture = readerTitleFixtures.get(z.uuid().parse(readControl[1]));
    const { held } = z
      .strictObject({ held: z.boolean() })
      .parse(JSON.parse(await readBody(request)));
    if (fixture === undefined) {
      send(404, { code: "fixture_not_found" });
      return;
    }
    const key =
      readControl[2] === "next-material-hold"
        ? "nextMaterialRead"
        : "personalRead";
    fixture[key]?.resolve();
    fixture[key] = held ? Promise.withResolvers() : null;
    send(200, { held });
    return;
  }
  const authorized = request.headers.authorization !== undefined;
  if (authorized && request.method === "GET")
    await (
      url.pathname.startsWith("/library/products/")
        ? [...readerTitleFixtures.values()].find(
            ({ product }) =>
              url.pathname === `/library/products/${product.slug}`,
          )
        : findReaderTitleLesson(
            url.pathname.startsWith("/materials/")
              ? url.pathname.slice("/materials/".length)
              : "",
          )?.fixture
    )?.personalRead?.promise;
  state.requests.push({
    authorized,
    method: request.method,
    path: `${url.pathname}${url.search}`,
  });
  if (request.method === "GET" && url.pathname.startsWith("/materials/")) {
    const target = findReaderTitleLesson(
      url.pathname.slice("/materials/".length),
    );
    if (target && target.fixture.lessons[1] === target.lesson)
      await target.fixture.nextMaterialRead?.promise;
  }
  await waitNavigationTask(url.pathname);
  const returnBuyer =
    request.headers.authorization === "Bearer navigation-return-buyer";
  const returnRef = "00000000-0000-4000-8000-000000000b03";
  if (
    returnBuyer &&
    url.pathname === `/accounts/current/billing/purchases/${returnRef}`
  ) {
    const ready = state.returnPurchaseReady;
    send(200, {
      purchaseRef: returnRef,
      state: ready ? "confirmed" : "pending",
      paymentUrl: null,
      snapshot: publicPrice,
      access: ready ? "ready" : "awaiting_payment",
      fiscalization: ready ? "confirmed" : "pending",
      confirmedAt: ready ? "2026-08-20T12:00:00.000Z" : null,
      periodEndsAt: null,
      retirementReason: null,
    });
    return;
  }
  const commerce = await commerceScenarioRoute(request, url, readBody);
  if (commerce !== null) return send(commerce.status, commerce.value);
  const search = authoringSearchRoute(request, url);
  if (search !== null) return send(search.status, search.value);
  const overview = authoringOverviewRoute(request, url);
  if (overview !== null) return send(overview.status, overview.value);
  // Ученики продукта (#1718) раньше людей (#1721): выдачу своего продукта ведёт двойник учеников.
  const learners = await productLearnersRoute(request, url, readBody);
  if (learners !== null) return send(learners.status, learners.value);
  const peopleRead = await peopleRoute(request, url, readBody);
  if (peopleRead !== null) return send(peopleRead.status, peopleRead.value);
  const materials = await authoringMaterialsRoute(request, url, readBody);
  if (materials !== null) return send(materials.status, materials.value);
  const collections = await contentCollectionsRoute(request, url, readBody);
  if (collections !== null) return send(collections.status, collections.value);
  // Двойник раздела «Продажи» отвечает только своим токенам, поэтому стоит раньше двойника
  // вкладки «Продажа», который отвечает каталогом цен любому владельцу.
  const salesCatalog = await salesCatalogRoute(request, url, readBody);
  if (salesCatalog !== null)
    return send(salesCatalog.status, salesCatalog.value);
  const sale = await productSaleRoute(request, url, readBody);
  if (sale !== null) return send(sale.status, sale.value);
  const salesPayments = await salesPaymentsRoute(request, url, readBody);
  if (salesPayments !== null)
    return send(salesPayments.status, salesPayments.value);
  // Авторская запись закрепа: набор сбрасывает ею общий кеш web, как это делает автор в жизни.
  if (url.pathname === "/authoring/home-pin" && request.method === "PUT") {
    const { expectedVersion, productId } = homePinSchema.parse(
      JSON.parse(await readBody(request)),
    );
    if (authorized) send(200, { productId, version: expectedVersion + 1 });
    else
      send(401, {
        code: "invalid_proof",
        status: 401,
        title: "Account verification failed",
        type: "urn:inside:problem:invalid_proof",
      });
    return;
  }
  const boundTask = /^\/library\/materials\/([^/]+)\/task$/u.exec(url.pathname);
  if (boundTask !== null) {
    if (authorized && practiceGate !== undefined) {
      practiceHeld = true;
      await practiceGate;
      practiceHeld = false;
    }
    if (practiceUnavailable) {
      send(503, { code: "dependency_unavailable" });
      return;
    }
    const material = lessons.find((item) => item.materialId === boundTask[1]);
    if (
      coexistingPracticeTask &&
      material !== undefined &&
      ["navigation-lesson-1", "navigation-lesson-3"].includes(material.slug)
    ) {
      const code =
        material.access === "free"
          ? "navigation-free-task"
          : "navigation-closed-task";
      const task = navigationTaskRoute(
        new URL(`/library/products/navigation-tasks/tasks/${code}`, url),
        authorized,
      );
      if (task === undefined)
        throw new Error("Missing explicit bound Task fixture");
      send(task.status, task.value);
    } else send(404, { code: "task_not_found" });
    return;
  }
  if (
    coexistingPracticeTask &&
    /^\/accounts\/current\/product-tasks\/navigation-(free|closed)-task\/submissions$/u.test(
      url.pathname,
    )
  ) {
    const code = url.pathname.split("/").at(-2);
    send(200, {
      code,
      currentVersion: 1,
      nextCursor: null,
      latestSubmittedAt: null,
      versions: [],
      submissions: [],
    });
    return;
  }
  if (/^\/library\/materials\/[^/]+\/practices$/u.test(url.pathname)) {
    send(200, {
      practices: coexistingPracticeTask
        ? [
            {
              practiceId: "historical:coexisting-practice",
              title: "Историческое условие",
              contextVersion: "a".repeat(64),
              reviewProtocolVersion: "2",
            },
          ]
        : [],
    });
    return;
  }
  if (request.method === "POST" && url.pathname === "/reading-activity/opens") {
    const input = z
      .strictObject({
        materialId: z.uuid(),
        contentVersion: z.number().int().positive(),
        commandId: z.uuid(),
      })
      .parse(JSON.parse(await readBody(request)));
    const titleRead = findReaderTitleLesson(input.materialId);
    if (authorized && titleRead !== undefined) {
      const { fixture } = titleRead;
      const replayed = fixture.commands.has(input.commandId);
      if (!replayed)
        fixture.opens.set(
          input.materialId,
          (fixture.opens.get(input.materialId) ?? 0) + 1,
        );
      fixture.commands.add(input.commandId);
      send(200, { openedAt: "2026-10-10T08:00:00.000Z", replayed });
      return;
    }
  }
  if (
    request.method === "POST" &&
    url.pathname === "/reading-activity/materials/query"
  ) {
    const input = z
      .strictObject({ materialIds: z.array(z.uuid()).min(1).max(100) })
      .parse(JSON.parse(await readBody(request)));
    if (
      authorized &&
      input.materialIds.every((id) => findReaderTitleLesson(id) !== undefined)
    ) {
      send(
        200,
        input.materialIds.map((materialId) => ({
          materialId,
          isRead: false,
          readAt: null,
          updatedAt: null,
          version: 0,
          updateNote: null,
          openedParts: null,
        })),
      );
      return;
    }
  }
  const awaitingLessonPayment =
    returnBuyer &&
    !state.returnPurchaseReady &&
    url.pathname === "/materials/navigation-lesson-3";
  const result = state.unavailable
    ? json(
        {
          code: "dependency_unavailable",
          retryable: true,
          status: 503,
          title: "Dependency unavailable",
          type: "urn:inside:problem:dependency_unavailable",
        },
        503,
      )
    : route(request.method, url, authorized && !awaitingLessonPayment);
  if (state.delayMs > 0)
    // deterministic-test-allow duration-wait: Synthetic backend latency exercises navigation; the browser assertions observe rendered state.
    await new Promise((resolve) => setTimeout(resolve, state.delayMs));
  if (result === undefined) {
    send(404, {
      code: "not_found",
      status: 404,
      title: "Not found",
      type: "urn:inside:problem:not_found",
    });
    return;
  }
  if (result.contentType !== undefined) {
    response.writeHead(result.status, {
      "cache-control": "public, max-age=31536000, immutable",
      "content-type": result.contentType,
      ...result.headers,
    });
    response.end(result.value);
    return;
  }
  send(result.status, result.value);
});

server.listen(port, "127.0.0.1", () => {
  console.log(`fake backend listens on http://127.0.0.1:${String(port)}`);
});
