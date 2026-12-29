import { Router } from 'express';
import Joi from 'joi';
import { requireAuth } from '../middleware/auth.js';
import { requireRole } from '../middleware/requireRole.js';
import { validate } from '../middleware/validate.js';
import * as preordersService from '../services/preorders.service.js';
import { PAYMENT_METHODS, type PaymentMethod } from '../services/transactions.service.js';
import { ok } from '../utils/response.js';
import { deliveryFeeField } from './transactions.js';

const router = Router();

const fields = {
  label: Joi.string().trim().min(2).max(100).required(),
  pickup_at: Joi.string().isoDate().required(),
  channel: Joi.string().valid('offline', 'whatsapp', 'ojol').default('offline'),
  order_type: Joi.string().valid('bawa_pulang', 'makan_di_tempat', 'antar').default('bawa_pulang'),
  surcharge: Joi.boolean().default(false),
  delivery_fee: deliveryFeeField,
  items: Joi.array()
    .items(Joi.object({
      product_id: Joi.string().uuid().required(),
      qty: Joi.number().integer().min(1).max(999).required(),
    }))
    .min(1).max(50).unique('product_id').required(),
  note: Joi.string().trim().max(300).allow('', null),
};

export const updateSchema = Joi.object(fields);
export const createSchema = Joi.object({ client_ref: Joi.string().uuid().required(), ...fields });
export const cancelSchema = Joi.object({
  reason: Joi.string().trim().min(5).max(500).required(),
  refund_amount: Joi.number().integer().min(0).max(999_999_999_999).default(0),
  refund_method: Joi.string().valid(...preordersService.REFUND_METHODS)
    .when('refund_amount', { is: Joi.number().greater(0), then: Joi.required(), otherwise: Joi.forbidden() }),
});
const processSchema = Joi.object({
  payment_method: Joi.string().valid(...PAYMENT_METHODS).required(),
  total_confirm: Joi.number().precision(2).min(0).required(),
});
export const paymentSchema = Joi.object({
  client_ref: Joi.string().uuid().required(),
  amount: Joi.number().integer().min(1).max(999_999_999).required(),
  payment_method: Joi.string().valid(...PAYMENT_METHODS).required(),
});
const idSchema = Joi.object({ id: Joi.string().uuid().required() });

router.use(requireAuth, requireRole('kasir', 'owner'));

router.get('/', async (_req, res) => {
  ok(res, await preordersService.listWaiting());
});

router.get('/refunds', async (_req, res) => {
  ok(res, await preordersService.listRefunds());
});

router.post('/', validate({ body: createSchema }), async (req, res) => {
  const { client_ref, ...input } = req.validated!.body as preordersService.PreorderInput & { client_ref: string };
  ok(res, await preordersService.createPreorder(req.auth!.id, client_ref, input), 201);
});

router.put('/:id', validate({ params: idSchema, body: updateSchema }), async (req, res) => {
  const { id } = req.validated!.params as { id: string };
  ok(res, await preordersService.updatePreorder(req.auth!.id, id, req.validated!.body as preordersService.PreorderInput));
});

router.post('/:id/cancel', validate({ params: idSchema, body: cancelSchema }), async (req, res) => {
  const { id } = req.validated!.params as { id: string };
  const body = req.validated!.body as Parameters<typeof preordersService.cancelPreorder>[2];
  ok(res, await preordersService.cancelPreorder(req.auth!.id, id, body));
});

router.post('/:id/process', validate({ params: idSchema, body: processSchema }), async (req, res) => {
  const { id } = req.validated!.params as { id: string };
  const body = req.validated!.body as { payment_method: PaymentMethod; total_confirm: number };
  ok(res, await preordersService.processPreorder(req.auth!.id, id, body.payment_method, body.total_confirm));
});

router.post('/:id/payments', validate({ params: idSchema, body: paymentSchema }), async (req, res) => {
  const { id } = req.validated!.params as { id: string };
  const body = req.validated!.body as { client_ref: string; amount: number; payment_method: PaymentMethod };
  ok(res, await preordersService.addPayment(req.auth!.id, id, body), 201);
});

export default router;
