from sqlalchemy.ext.declarative import declarative_base
from .administrative_unit import AdministrativeUnit
from .polling_station import PollingStation
from .elector import Elector
from .elector_migration import ElectorMigration
from .data_quality_queue import DataQualityQueue
from .elector_address import ElectorAddress
from .elector_polling_mapping import ElectorPollingMapping

Base = declarative_base()
