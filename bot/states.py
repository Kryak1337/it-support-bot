from aiogram.fsm.state import State, StatesGroup

class ConsultationStates(StatesGroup):
    waiting_for_problem = State()
    consultation_ready = State()
    waiting_for_diagnostic = State()