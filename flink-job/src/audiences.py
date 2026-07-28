import json
from datetime import datetime, timezone
from pyflink.datastream import KeyedProcessFunction
from pyflink.datastream.state import ValueStateDescriptor
from pyflink.common.typeinfo import Types
from schemas import AudienceMessage

class AudienceDetectionFunction(KeyedProcessFunction):
    def __init__(self):
        super().__init__()
        
    def open(self, runtime_context):
        self.view_count_state = runtime_context.get_state(ValueStateDescriptor("view_count_state", Types.INT()))
        self.cart_count_state = runtime_context.get_state(ValueStateDescriptor("cart_count_state", Types.INT()))
        self.purchase_count_state = runtime_context.get_state(ValueStateDescriptor("purchase_count_state", Types.INT()))
        self.purchase_amount_state = runtime_context.get_state(ValueStateDescriptor("purchase_amount_state", Types.FLOAT()))
        self.tech_view_count_state = runtime_context.get_state(ValueStateDescriptor("tech_view_count_state", Types.INT()))
        self.cart_remove_count_state = runtime_context.get_state(ValueStateDescriptor("cart_remove_count_state", Types.INT()))
        self.night_event_count_state = runtime_context.get_state(ValueStateDescriptor("night_event_count_state", Types.INT()))
        self.total_event_count_state = runtime_context.get_state(ValueStateDescriptor("total_event_count_state", Types.INT()))
        self.audiences_state = runtime_context.get_state(ValueStateDescriptor("audiences_state", Types.STRING()))
        self.last_activity_state = runtime_context.get_state(ValueStateDescriptor("last_activity_state", Types.LONG()))
        self.session_ids_state = runtime_context.get_state(ValueStateDescriptor("session_ids_state", Types.STRING()))
        self.cart_timer_state = runtime_context.get_state(ValueStateDescriptor("cart_timer_state", Types.LONG()))
        self.churn_timer_state = runtime_context.get_state(ValueStateDescriptor("churn_timer_state", Types.LONG()))

    def process_element(self, event, ctx):
        # Read current states
        view_count = self.view_count_state.value() or 0
        cart_count = self.cart_count_state.value() or 0
        purchase_count = self.purchase_count_state.value() or 0
        purchase_amount = self.purchase_amount_state.value() or 0.0
        tech_view_count = self.tech_view_count_state.value() or 0
        cart_remove_count = self.cart_remove_count_state.value() or 0
        night_event_count = self.night_event_count_state.value() or 0
        total_event_count = self.total_event_count_state.value() or 0
        audiences = set(json.loads(self.audiences_state.value() or "[]"))
        last_activity = self.last_activity_state.value() or 0
        
        # Update states
        total_event_count += 1
        self.total_event_count_state.update(total_event_count)
        
        dt = datetime.fromtimestamp(event.event_time / 1000.0, tz=timezone.utc)
        if dt.hour >= 20 or dt.hour < 5:
            night_event_count += 1
            self.night_event_count_state.update(night_event_count)
            
        if event.event_type == 'VIEW_PRODUCT':
            view_count += 1
            self.view_count_state.update(view_count)
            if event.category and event.category.lower() == 'technology':
                tech_view_count += 1
                self.tech_view_count_state.update(tech_view_count)
        elif event.event_type == 'ADD_TO_CART':
            cart_count += 1
            self.cart_count_state.update(cart_count)
            # Event-time timer keeps the rule aligned with the simulator's virtual clock.
            cart_timer = event.event_time + 15 * 60 * 1000
            ctx.timer_service().register_event_time_timer(cart_timer)
            self.cart_timer_state.update(cart_timer)
        elif event.event_type == 'REMOVE_FROM_CART':
            cart_remove_count += 1
            self.cart_remove_count_state.update(cart_remove_count)
        elif event.event_type == 'PURCHASE':
            purchase_count += 1
            self.purchase_count_state.update(purchase_count)
            purchase_amount += (event.amount or 0.0)
            self.purchase_amount_state.update(purchase_amount)
            # Clear cart timer if purchased
            cart_timer = self.cart_timer_state.value()
            if cart_timer:
                ctx.timer_service().delete_event_time_timer(cart_timer)
                self.cart_timer_state.clear()
                
        # Register churn timer: 30 min event time after last activity
        if last_activity > 0:
            # Delete old churn timer
            old_churn_timer = self.churn_timer_state.value()
            if old_churn_timer:
                ctx.timer_service().delete_event_time_timer(old_churn_timer)
                
        new_churn_timer = event.event_time + 30 * 60 * 1000
        ctx.timer_service().register_event_time_timer(new_churn_timer)
        self.churn_timer_state.update(new_churn_timer)
        self.last_activity_state.update(event.event_time)

        # Evaluate rules
        new_audiences = set()
        
        if view_count >= 4 and cart_count >= 1 and purchase_count == 0:
            new_audiences.add("HIGH_PURCHASE_INTENT")
            
        if purchase_count >= 3:
            new_audiences.add("FREQUENT_CUSTOMER")
            
        if event.event_type == 'PURCHASE' and (event.amount or 0.0) >= 1500:
            new_audiences.add("PREMIUM_CUSTOMER")
        elif "PREMIUM_CUSTOMER" in audiences:
            new_audiences.add("PREMIUM_CUSTOMER") # maintain if already has it
            
        if "CART_ABANDONER" in audiences and purchase_count == 0:
            new_audiences.add("CART_ABANDONER")
            
        if view_count >= 5 and (tech_view_count / view_count) >= 0.6:
            new_audiences.add("TECH_INTERESTED")
            
        if view_count >= 10 and purchase_count == 0:
            new_audiences.add("EXPLORER")
            
        if min(cart_count, cart_remove_count) >= 3:
            new_audiences.add("INDECISIVE")
            
        if total_event_count >= 5 and (night_event_count / total_event_count) >= 0.6:
            new_audiences.add("NIGHT_BUYER")
            
        if "CHURN_RISK" in audiences:
            # If they had churn risk but came back, they might exit churn risk
            if purchase_count > 0:
                 pass # They came back and bought something? Wait, they are active now.
            # We'll just leave them out of new_audiences to naturally EXIT, since they just had an event (active).

        # Compare and emit
        event_iso = datetime.fromtimestamp(event.event_time / 1000.0, tz=timezone.utc).isoformat()
        
        entered = new_audiences - audiences
        exited = audiences - new_audiences
        
        for aud in entered:
            msg = AudienceMessage("AUDIENCE_MEMBERSHIP", event.user_id, aud, "ENTER", event_iso)
            yield json.dumps(msg.__dict__)
            
        for aud in exited:
            msg = AudienceMessage("AUDIENCE_MEMBERSHIP", event.user_id, aud, "EXIT", event_iso)
            yield json.dumps(msg.__dict__)
            
        self.audiences_state.update(json.dumps(list(new_audiences)))

    def on_timer(self, timestamp, ctx):
        audiences = set(json.loads(self.audiences_state.value() or "[]"))
        purchase_count = self.purchase_count_state.value() or 0
        user_id = str(ctx.get_current_key())
        
        event_iso = datetime.fromtimestamp(timestamp / 1000.0, tz=timezone.utc).isoformat()
        
        cart_timer = self.cart_timer_state.value()
        if cart_timer == timestamp:
            # CART_ABANDONER timer fired
            if purchase_count == 0 and "CART_ABANDONER" not in audiences:
                audiences.add("CART_ABANDONER")
                msg = AudienceMessage("AUDIENCE_MEMBERSHIP", user_id, "CART_ABANDONER", "ENTER", event_iso)
                yield json.dumps(msg.__dict__)
                self.audiences_state.update(json.dumps(list(audiences)))
                self.cart_timer_state.clear()
                
        churn_timer = self.churn_timer_state.value()
        if churn_timer == timestamp:
            # CHURN_RISK timer fired
            if "FREQUENT_CUSTOMER" in audiences and "CHURN_RISK" not in audiences:
                audiences.add("CHURN_RISK")
                msg = AudienceMessage("AUDIENCE_MEMBERSHIP", user_id, "CHURN_RISK", "ENTER", event_iso)
                yield json.dumps(msg.__dict__)
                self.audiences_state.update(json.dumps(list(audiences)))
                self.churn_timer_state.clear()
