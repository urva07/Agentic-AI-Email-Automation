from abc import ABC, abstractmethod


class BaseConnector(ABC):

    @abstractmethod
    def fetch(self, checkpoint=None):
        pass

    @abstractmethod
    def get_source_id(self, item):
        pass